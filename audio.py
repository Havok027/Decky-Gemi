import asyncio
import io
import math
import os
import shutil
import wave
from array import array
from typing import Optional

import decky  # type: ignore

RATE = 16000
SECOND = RATE * 2
LIMIT = 30 * SECOND
COMMANDS = (
    ["parec", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=50"],
    ["gst-launch-1.0", "-q", "pulsesrc", "!", f"audio/x-raw,format=S16LE,rate={RATE},channels=1", "!", "fdsink", "fd=1"],
)


def level_of(chunk: bytes) -> float:
    samples = array("h", chunk[: len(chunk) // 2 * 2])
    if not samples:
        return 0.0
    rms = math.sqrt(sum(s * s for s in samples) / len(samples))
    return min(1.0, math.sqrt(rms / 8000))


class Recorder:
    """Captura o microfone em memória; nenhum arquivo temporário é criado."""

    def __init__(self) -> None:
        self.pcm = bytearray()
        self.proc: Optional[asyncio.subprocess.Process] = None
        self.task: Optional[asyncio.Task] = None

    async def start(self) -> str:
        await self.cancel()
        command = next((c for c in COMMANDS if shutil.which(c[0])), None)
        if not command:
            return "MIC"
        env = dict(os.environ)
        env.pop("LD_LIBRARY_PATH", None)  # o do Decky quebra binários do sistema
        env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid() or 1000}")
        try:
            self.proc = await asyncio.create_subprocess_exec(
                *command, env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
            first = await asyncio.wait_for(self.proc.stdout.read(3200), 3)
        except (OSError, asyncio.TimeoutError):
            first = b""
        if not first:
            await self.cancel()
            return "MIC"
        self.pcm.extend(first)
        self.task = asyncio.create_task(self._read(self.proc))
        return ""

    async def _read(self, proc: asyncio.subprocess.Process) -> None:
        while len(self.pcm) < LIMIT:
            chunk = await proc.stdout.read(3200)
            if not chunk:
                break
            self.pcm.extend(chunk)
            await decky.emit("gemi_audio_level", level_of(chunk))
        if proc.returncode is None and len(self.pcm) >= LIMIT:
            proc.terminate()
            await decky.emit("gemi_audio_level", -1)  # limite atingido

    async def stop(self) -> float:
        proc, task = self.proc, self.task
        self.proc = self.task = None
        if proc:
            if proc.returncode is None:
                proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 2)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return len(self.pcm) / SECOND

    async def cancel(self) -> None:
        await self.stop()
        self.pcm = bytearray()

    def wav(self) -> bytes:
        out = io.BytesIO()
        with wave.open(out, "wb") as fh:
            fh.setnchannels(1)
            fh.setsampwidth(2)
            fh.setframerate(RATE)
            fh.writeframes(bytes(self.pcm))
        return out.getvalue()
