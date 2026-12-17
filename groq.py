"""Groq: chat somente texto, muito rápido, e transcrição de áudio (Whisper). O plano grátis limita tokens por minuto, por isso o contexto é curto."""
import json
import urllib.error
import urllib.request
import uuid
from typing import Any, Dict, List

import openai_compat
from ai_http import ssl_context
from openai_compat import dead_until, error_code  # noqa: F401

BASE = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
STT_MODEL = "whisper-large-v3-turbo"  # só transcreve (áudio -> texto); não é modelo de chat e não entra em MODELS
MODELS = [(DEFAULT_MODEL, "best"), ("openai/gpt-oss-20b", "fast"), ("qwen/qwen3.8-27b", "fast")]


def options() -> list:
    return MODELS


def queue(pref: str, image: bool = False) -> List[str]:
    return list(dict.fromkeys([pref, *(m for m, _ in MODELS)]))


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str, timeout: float = 30) -> Dict[str, Any]:
    body: Dict[str, Any] = {"model": model, "messages": openai_compat.messages(contents, system),
                            "max_completion_tokens": 2048}
    extra = {"reasoning_effort": "low"} if "gpt-oss" in model else {"reasoning_format": "hidden"}
    try:
        return openai_compat.chat(BASE + "/chat/completions", key, {**body, **extra}, timeout)
    except urllib.error.HTTPError as err:
        if err.code != 400:
            raise
        return openai_compat.chat(BASE + "/chat/completions", key, body, timeout)


def check_model(key: str, model: str) -> None:
    openai_compat.request(f"{BASE}/models/{model}", key)


def transcribe(key: str, wav: bytes, timeout: float = 30) -> str:
    """Whisper: converte o áudio em texto para os modelos que não aceitam áudio."""
    edge = uuid.uuid4().hex
    fields = {"model": STT_MODEL, "response_format": "json", "temperature": "0"}
    body = b"".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    body += (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
             f'Content-Type: audio/wav\r\n\r\n').encode() + wav + f"\r\n--{edge}--\r\n".encode()
    headers = {"User-Agent": openai_compat.AGENT, "Authorization": f"Bearer {key}",
               "Content-Type": f"multipart/form-data; boundary={edge}"}
    req = urllib.request.Request(BASE + "/audio/transcriptions", data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as res:
        return str(json.load(res).get("text") or "").strip()
