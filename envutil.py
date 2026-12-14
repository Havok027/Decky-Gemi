"""Ambiente limpo e localização do CLI do Claude. Adaptado do plugin claude-deck (código aberto)."""
import os
import shutil
import sys
from typing import Dict, Optional


def clean_env(home: str = "") -> Dict[str, str]:
    """Ambiente para processos filhos.

    O Decky é um binário PyInstaller e injeta o próprio LD_LIBRARY_PATH e certificados; sem esta limpeza o
    `claude` (e o curl do instalador) carrega bibliotecas erradas.
    """
    env = dict(os.environ)
    meipass = getattr(sys, "_MEIPASS", None)
    for var in ("LD_LIBRARY_PATH", "LD_PRELOAD"):
        orig = env.pop(var + "_ORIG", None)
        if orig is not None:
            env[var] = orig
            continue
        kept = [p for p in env.get(var, "").split(":") if p and "/_MEI" not in p and not (meipass and p.startswith(meipass))]
        if kept:
            env[var] = ":".join(kept)
        else:
            env.pop(var, None)
    for var in ("PYTHONHOME", "PYTHONPATH", "PYTHONSAFEPATH", "_MEIPASS2", "CLAUDECODE"):
        env.pop(var, None)
    for var in ("SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
        value = env.get(var)
        if value and (not os.path.exists(value) or "/_MEI" in value or (meipass and value.startswith(meipass))):
            env.pop(var, None)
    if home:
        env["HOME"] = home
        env["PATH"] = ":".join([os.path.join(home, ".local", "bin"), env.get("PATH", "/usr/local/bin:/usr/bin:/bin")])
    return env


def find_claude(home: str, env: Optional[Dict[str, str]] = None) -> Optional[str]:
    """Caminho do executável `claude` (PATH ou pastas comuns de instalação)."""
    found = shutil.which("claude", path=(env or {}).get("PATH"))
    if found:
        return found
    for base in (os.path.join(home, ".local", "bin"), "/usr/local/bin", os.path.join(home, ".claude", "local"),
                 os.path.join(home, ".npm-global", "bin"), "/opt/claude/bin"):
        path = os.path.join(base, "claude")
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None
