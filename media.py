import asyncio
import base64
import shutil
import signal
from pathlib import Path

import decky  # type: ignore

from session import session_env


async def _run(command: list, timeout: float) -> None:
    proc = await asyncio.create_subprocess_exec(
        *command, env=session_env(), stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    try:
        await asyncio.wait_for(proc.wait(), timeout)
    except asyncio.TimeoutError:
        proc.send_signal(signal.SIGINT)  # alguns gst gravam o quadro e não encerram
        try:
            await asyncio.wait_for(proc.wait(), 1)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
    finally:
        if proc.returncode is None:
            proc.kill()


class Screenshot:
    """Mantém no máximo um print temporário, apagado após o envio ou descarte."""

    @property
    def path(self) -> Path:
        return Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "print.png"

    def discard(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError as err:
            decky.logger.warning(f"Print: não apagou o arquivo: {err}")

    def b64(self) -> str:
        """PNG em base64 (síncrono; chame com asyncio.to_thread)."""
        try:
            return base64.b64encode(self.path.read_bytes()).decode() if self.path.is_file() else ""
        except OSError:
            return ""

    async def take(self) -> bool:
        self.discard()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        commands = (
            (["gst-launch-1.0", "-q", "-e", "pipewiresrc", "do-timestamp=true", "num-buffers=5", "!",
              "videoconvert", "!", "pngenc", "snapshot=true", "!", "filesink", f"location={self.path}"], 3),
            (["gamescopectl", "screenshot", str(self.path)], 3),
        )
        for command, timeout in commands:
            if not shutil.which(command[0]):
                continue
            try:
                await _run(command, timeout)
                # gamescopectl grava o arquivo depois de retornar
                for _ in range(10):
                    if self.path.is_file() and self.path.stat().st_size > 10_000:
                        await asyncio.sleep(0.2)
                        return True
                    await asyncio.sleep(0.2)
            except OSError as err:
                decky.logger.warning(f"Print: {err}")
            self.discard()
        return False
