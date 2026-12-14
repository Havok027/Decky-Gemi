"""Groq: somente texto, muito rápido. O plano grátis limita tokens por minuto, por isso o contexto é curto."""
import urllib.error
from typing import Any, Dict, List

import openai_compat
from openai_compat import dead_until, error_code  # noqa: F401

BASE = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MODELS = [(DEFAULT_MODEL, "best"), ("openai/gpt-oss-20b", "fast"), ("qwen/qwen3.8-27b", "fast")]


def options() -> list:
    return MODELS


def queue(pref: str) -> List[str]:
    return list(dict.fromkeys([pref, *(m for m, _ in MODELS)]))


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str, timeout: float = 30) -> Dict[str, Any]:
    body: Dict[str, Any] = {"model": model, "messages": openai_compat.messages(contents[-7:], system),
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
