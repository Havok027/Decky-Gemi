import asyncio
import io
import math
import os
import shutil
import signal
import time
import wave
from array import array
from pathlib import Path
from typing import Optional

import decky  # type: ignore

from session import session_env

RATE = 16000
SECOND = RATE * 2
LIMIT = 30 * SECOND
COMMANDS = (
    # "{file}": grava em arquivo, como no Decky-AI; os demais entregam pela saída padrão.
    ["pw-record", f"--rate={RATE}", "--channels=1", "--format=s16", "{file}"],
    ["parec", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=50"],
    ["parecord", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1"],
    ["gst-launch-1.0", "-q", "pulsesrc", "!", f"audio/x-raw,format=S16LE,rate={RATE},channels=1", "!", "fdsink", "fd=1"],
)


def level_of(chunk: bytes) -> float:
    samples = array("h", chunk[: len(chunk) // 2 * 2])
    if not samples:
        return 0.0
    rms = math.sqrt(sum(s * s for s in samples) / len(samples))
    return min(1.0, math.sqrt(rms / 8000))


def temp_file() -> Path:
    return Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "voice.wav"


PLAYERS = ("pw-play", "paplay")


class Recorder:
    """Guarda o som na memória; o arquivo do pw-record é apagado ao parar."""

    def __init__(self) -> None:
        self.pcm = bytearray()
        self.proc: Optional[asyncio.subprocess.Process] = None
        self.task: Optional[asyncio.Task] = None
        self.to_file = False
        self.offset = 0
        self.clips: dict = {}  # últimos áudios enviados, só na memória

    def keep(self, clip: bytes) -> int:
        key = int(time.time() * 1000)
        self.clips[key] = clip
        while len(self.clips) > 5:
            del self.clips[next(iter(self.clips))]
        return key

    async def play(self, key: int) -> bool:
        """Toca um áudio enviado; key 0 toca a gravação ainda anexada."""
        clip = self.clips.get(key) if key else (self.wav() if self.pcm else None)
        if not clip:
            return False
        path = temp_file().with_name("play.wav")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(clip)
        try:
            for name in PLAYERS:
                if not shutil.which(name):
                    continue
                proc = await asyncio.create_subprocess_exec(
                    name, str(path), env=session_env(),
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                try:
                    if await asyncio.wait_for(proc.wait(), 35) == 0:
                        return True
                except asyncio.TimeoutError:
                    proc.kill()
                    await proc.wait()
            return False
        finally:
            path.unlink(missing_ok=True)

    async def _next(self) -> bytes:
        """Próximo trecho de som; vazio quando o processo termina."""
        if not self.to_file:
            return await self.proc.stdout.read(3200)
        while True:
            running = self.proc.returncode is None
            chunk = self._from_file()
            if chunk or not running:
                return chunk
            await asyncio.sleep(0.1)

    def _from_file(self) -> bytes:
        try:
            with open(temp_file(), "rb") as fh:
                if not self.offset:
                    mark = fh.read(4096).find(b"data")
                    if mark < 0:
                        return b""
                    self.offset = mark + 8
                fh.seek(self.offset)
                chunk = fh.read()
        except OSError:
            return b""
        chunk = chunk[: len(chunk) // 2 * 2]
        self.offset += len(chunk)
        return chunk

    async def start(self) -> str:
        """Retorna "" se começou, ou "MIC|detalhe"."""
        await self.cancel()
        temp_file().parent.mkdir(parents=True, exist_ok=True)
        detail = "nenhuma ferramenta de gravação encontrada"
        for command in COMMANDS:
            if not shutil.which(command[0]):
                continue
            self.to_file, self.offset = "{file}" in command, 0
            try:
                self.proc = await asyncio.create_subprocess_exec(
                    *[str(temp_file()) if part == "{file}" else part for part in command], env=session_env(),
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
                first = await asyncio.wait_for(self._next(), 3)
            except (OSError, asyncio.TimeoutError) as err:
                first, detail = b"", f"{command[0]}: {err or 'sem resposta'}"
            if first:
                self.pcm.extend(first)
                self.task = asyncio.create_task(self._read())
                return ""
            if self.proc:
                if self.proc.returncode is None:
                    self.proc.kill()
                _, error = await self.proc.communicate()
                text = error.decode(errors="ignore").strip()[-120:]
                detail = f"{command[0]}: {text or 'sem dados'}"
            decky.logger.warning(f"Áudio: {detail}")
            await self.cancel()
        return f"MIC|{detail}"

    async def _read(self) -> None:
        while len(self.pcm) < LIMIT:
            chunk = await self._next()
            if not chunk:
                break
            self.pcm.extend(chunk)
            await decky.emit("gemi_audio_level", level_of(chunk[-3200:]))
        if len(self.pcm) >= LIMIT:
            await decky.emit("gemi_audio_level", -1)  # limite atingido

    async def stop(self) -> float:
        proc, task = self.proc, self.task
        self.task = None
        if proc and proc.returncode is None:
            proc.send_signal(signal.SIGINT)
            try:
                await asyncio.wait_for(proc.wait(), 2)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
        if task:
            try:
                await asyncio.wait_for(task, 1)  # recolhe o fim do áudio
            except asyncio.TimeoutError:
                pass
        self.proc = None
        temp_file().unlink(missing_ok=True)
        return len(self.pcm) / SECOND

    async def cancel(self) -> None:
        await self.stop()
        self.pcm = bytearray()

    @property
    def silent(self) -> bool:
        return not any(self.pcm)

    def wav(self) -> bytes:
        out = io.BytesIO()
        with wave.open(out, "wb") as fh:
            fh.setnchannels(1)
            fh.setsampwidth(2)
            fh.setframerate(RATE)
            fh.writeframes(bytes(self.pcm))
        return out.getvalue()
