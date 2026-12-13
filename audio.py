import asyncio
import io
import math
import os
import shutil
import wave
from array import array
from typing import Optional

import decky  # type: ignore

from media import session_env

RATE = 16000
SECOND = RATE * 2
LIMIT = 30 * SECOND
COMMANDS = (
    ["parec", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=50"],
    ["parecord", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1"],
    ["gst-launch-1.0", "-q", "pulsesrc", "!", f"audio/x-raw,format=S16LE,rate={RATE},channels=1", "!", "fdsink", "fd=1"],
    ["pw-record", f"--rate={RATE}", "--channels=1", "--format=s16", "-"],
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
        # Tenta cada ferramenta até uma delas entregar som.
        for command in COMMANDS:
            if not shutil.which(command[0]):
                continue
            try:
                self.proc = await asyncio.create_subprocess_exec(
                    *command, env=session_env(), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
                first = await asyncio.wait_for(self.proc.stdout.read(3200), 3)
            except (OSError, asyncio.TimeoutError):
                first = b""
            if first:
                break
            await self.cancel()
        else:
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
