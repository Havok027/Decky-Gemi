"""Provedor Claude local: roda o CLI `claude` em segundo plano, com a conta já logada (sem API paga)."""
import asyncio
import json
import os
import re
import signal
from typing import Any, Callable, Dict, List, Optional

from envutil import clean_env, find_claude

DEFAULT_MODEL = "claude-haiku-5-5"
MODELS = [("claude-haiku-5-5", "fast"), ("claude-sonnet-5-5", "best"), ("claude-opus-5-5", "best")]
TIMEOUT = 150  # segundos para a resposta completa
LOGIN_RE = re.compile(r"not logged in|please run /login|/login|authentication|invalid api key|oauth|credentials", re.I)
LIMIT_RE = re.compile(r"usage limit|limit reached|rate limit|quota|overloaded|too many requests", re.I)


class ClaudeError(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


def build_input(contents: list) -> List[Dict[str, Any]]:
    """Histórico em texto + a pergunta atual (com imagens) como blocos de uma única mensagem do usuário."""
    *past, last = contents
    lines = []
    for item in past:
        text = " ".join(p.get("text", "") for p in item["parts"] if p.get("text", "").strip()).strip()
        if text:
            lines.append(f"{'Assistant' if item['role'] == 'model' else 'User'}: {text}")
    blocks: List[Dict[str, Any]] = []
    if lines:
        blocks.append({"type": "text", "text": "[Conversation so far]\n" + "\n".join(lines[-10:]) + "\n[End of conversation so far]"})
    for part in last["parts"]:
        data = part.get("inlineData")
        if data and data["mimeType"].startswith("image/"):
            blocks.append({"type": "image", "source": {"type": "base64", "media_type": data["mimeType"], "data": data["data"]}})
        elif part.get("text", "").strip():
            blocks.append({"type": "text", "text": part["text"]})
    return blocks


def command(path: str, model: str, search: bool, system: str) -> List[str]:
    tools = "WebSearch,WebFetch" if search else ""
    cmd = [path, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
           "--no-session-persistence", "--model", model, "--append-system-prompt", system, "--tools", tools]
    if search:
        cmd += ["--allowedTools", "WebSearch", "WebFetch"]
    return cmd


def parse_output(out: str) -> Dict[str, Any]:
    """Texto final do stream-json; ClaudeError se o CLI devolveu erro."""
    result: Optional[Dict[str, Any]] = None
    texts: List[str] = []
    for line in out.splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if obj.get("type") == "result":
            result = obj
        elif obj.get("type") == "assistant":
            texts += [b.get("text", "") for b in (obj.get("message") or {}).get("content") or [] if b.get("type") == "text"]
    if result is None:
        raise ClaudeError("CLAUDE_FAIL")
    text = (result.get("result") or "").strip() or "".join(texts).strip()
    if result.get("is_error"):
        raise ClaudeError(error_code(text), text[:200])
    return {"text": text, "sources": []}


def error_code(text: str) -> str:
    if LOGIN_RE.search(text):
        return "CLAUDE_LOGIN"
    if LIMIT_RE.search(text):
        return "QUOTA"
    return "CLAUDE_FAIL"


async def run(contents: list, search: bool, system: str, model: str, home: str, cwd: str,
              cancelled: Callable[[], bool]) -> Dict[str, Any]:
    env = clean_env(home)
    path = find_claude(home, env)
    if not path:
        raise ClaudeError("CLAUDE_MISSING")
    message = {"type": "user", "message": {"role": "user", "content": build_input(contents)}, "parent_tool_use_id": None}
    try:
        proc = await asyncio.create_subprocess_exec(
            *command(path, model, search, system), cwd=cwd, env=env, limit=1 << 26, start_new_session=True,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    except OSError as err:
        raise ClaudeError("CLAUDE_MISSING", str(err))
    job = asyncio.ensure_future(proc.communicate((json.dumps(message, ensure_ascii=False) + "\n").encode()))
    waited = 0.0
    try:
        while not job.done():
            await asyncio.wait({job}, timeout=0.5)
            waited += 0.5
            if cancelled():
                raise ClaudeError("CANCELLED")
            if waited >= TIMEOUT:
                raise ClaudeError("TIMEOUT")
    except BaseException:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        job.cancel()
        try:
            await asyncio.wait_for(proc.wait(), 3)  # recolhe o processo encerrado
        except Exception:
            pass
        raise
    out, err = job.result()
    text = out.decode("utf-8", "replace")
    try:
        return parse_output(text)
    except ClaudeError as exc:
        if exc.code == "CLAUDE_FAIL" and LOGIN_RE.search(err.decode("utf-8", "replace")):
            raise ClaudeError("CLAUDE_LOGIN")
        raise
