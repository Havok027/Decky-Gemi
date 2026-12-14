"""Instalação, login e status do Claude Code (CLI) no aparelho. Adaptado do plugin claude-deck."""
import asyncio
import json
import os
import re
import signal
from typing import Any, Dict, List, Optional

from envutil import clean_env, find_claude

INSTALL_CMD = "curl -fsSL https://claude.ai/install.sh | bash"
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
URL = re.compile(r"https?://[^\s\"'<>]+")


class Setup:
    """Um trabalho por vez (instalar ou entrar). A interface consulta o andamento em job()."""

    def __init__(self) -> None:
        self.home = ""
        self.kind = ""
        self.lines: List[str] = []
        self.url = ""
        self.done = False
        self.ok = False
        self.proc: Optional[asyncio.subprocess.Process] = None

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.returncode is None

    def job(self) -> Dict[str, Any]:
        return {"kind": self.kind, "running": self.running, "done": self.done, "ok": self.ok,
                "url": self.url, "lines": self.lines[-6:]}

    async def _start(self, kind: str, cmd: List[str], env: Dict[str, str], stdin: bool = False) -> bool:
        if self.running:
            return False
        self.kind, self.lines, self.url, self.done, self.ok = kind, [], "", False, False
        try:
            self.proc = await asyncio.create_subprocess_exec(
                *cmd, env=env, start_new_session=True, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                stdin=asyncio.subprocess.PIPE if stdin else asyncio.subprocess.DEVNULL)
        except OSError as err:
            self.lines, self.done = [str(err)[:200]], True
            return False
        asyncio.ensure_future(self._pump(self.proc))
        return True

    async def install(self) -> bool:
        return await self._start("install", ["bash", "-c", INSTALL_CMD], clean_env(self.home))

    async def login(self) -> bool:
        env = clean_env(self.home)
        path = find_claude(self.home, env)
        if not path:
            return False
        env["BROWSER"] = "/bin/true"  # o navegador é aberto pelo Steam, não pelo serviço
        return await self._start("login", [path, "auth", "login", "--claudeai"], env, stdin=True)

    async def submit_code(self, code: str) -> bool:
        proc = self.proc
        if not (self.running and proc and proc.stdin) or not code.strip():
            return False
        try:
            proc.stdin.write((code.strip() + "\n").encode())
            await proc.stdin.drain()
            return True
        except (BrokenPipeError, ConnectionResetError):
            return False

    async def _pump(self, proc: asyncio.subprocess.Process) -> None:
        assert proc.stdout is not None
        async for raw in proc.stdout:
            line = ANSI.sub("", raw.decode("utf-8", "replace")).strip()
            if not line:
                continue
            match = URL.search(line) if self.kind == "login" else None
            if match:
                self.url = match.group(0)
            else:
                self.lines = (self.lines + [line[:200]])[-30:]
        self.ok = await proc.wait() == 0
        self.done = True

    async def cancel(self) -> None:
        if self.running and self.proc:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass


async def _run(cmd: List[str], env: Dict[str, str], timeout: float = 15.0) -> tuple:
    try:
        proc = await asyncio.create_subprocess_exec(*cmd, env=env, stdin=asyncio.subprocess.DEVNULL,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return proc.returncode, out.decode("utf-8", "replace")
    except (OSError, asyncio.TimeoutError):
        return -1, ""


async def status(home: str) -> Dict[str, Any]:
    """{found, version, logged_in, email}. Só consulta o CLI; não gasta cota."""
    env = clean_env(home)
    path = find_claude(home, env)
    result: Dict[str, Any] = {"found": bool(path), "version": "", "logged_in": False, "email": ""}
    if not path:
        return result
    rc, out = await _run([path, "--version"], env)
    if rc == 0:
        result["version"] = out.strip().split(" ")[0]
    rc, out = await _run([path, "auth", "status"], env)
    try:
        data = json.loads(out)
        result["logged_in"] = bool(data.get("loggedIn"))
        result["email"] = data.get("email", "")
    except ValueError:
        result["logged_in"] = rc == 0 and bool(out.strip())
    return result
