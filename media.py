import asyncio
import os
import shutil
import signal
from pathlib import Path
from typing import Dict

import decky  # type: ignore


def session_env() -> Dict[str, str]:
    """Liga as ferramentas de mídia à sessão do usuário do Modo de Jogo."""
    env = dict(os.environ)
    env.pop("LD_LIBRARY_PATH", None)  # o do Decky quebra binários do sistema
    try:
        uid = os.stat(decky.DECKY_USER_HOME).st_uid
    except (OSError, AttributeError):
        uid = 1000
    run = f"/run/user/{uid}"
    env.update({"XDG_RUNTIME_DIR": run, "DBUS_SESSION_BUS_ADDRESS": f"unix:path={run}/bus",
                "PULSE_SERVER": f"unix:{run}/pulse/native", "PIPEWIRE_REMOTE": "pipewire-0"})
    env.setdefault("GAMESCOPE_WAYLAND_DISPLAY", "gamescope-0")
    return env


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
        self.path.unlink(missing_ok=True)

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
