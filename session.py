import os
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
