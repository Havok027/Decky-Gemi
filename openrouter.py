"""OpenRouter: só modelos gratuitos. A lista com visão vem da API pública (cache de 6 h)."""
import time
from typing import Any, Dict, List

import openai_compat
from openai_compat import dead_until, error_code  # noqa: F401

BASE = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openrouter/free"
STATIC = ["nvidia/nemotron-3.5-super-vl:free", "google/gemma-4-31b-it:free", "google/gemma-4-26b-a4b-it:free"]
MODELS = [(DEFAULT_MODEL, "best")] + [(m, "fast") for m in STATIC]
CACHE: Dict[str, Any] = {"at": 0.0, "ids": []}


def free_vision(data: Dict[str, Any]) -> List[str]:
    return [m["id"] for m in data.get("data", [])
            if m.get("id", "").endswith(":free") and not any(x in m["id"] for x in ("safety", "guard"))
            and "image" in (m.get("architecture") or {}).get("input_modalities", [])]


def options() -> list:
    ids = CACHE["ids"]
    return [(DEFAULT_MODEL, "best")] + [(m, "fast") for m in ids] if ids else MODELS


def queue(pref: str) -> List[str]:
    if time.time() - CACHE["at"] > 6 * 3600:
        try:
            CACHE["ids"] = free_vision(openai_compat.request(BASE + "/models", "", timeout=8))
            CACHE["at"] = time.time()
        except (OSError, ValueError, KeyError, TypeError):
            CACHE["at"] = time.time() - 6 * 3600 + 300  # falhou: usa a lista fixa e tenta em 5 min
    live = CACHE["ids"]
    rest = [m for m in STATIC if m in live] + [m for m in live if m not in STATIC] if live else STATIC
    return list(dict.fromkeys([pref, DEFAULT_MODEL, *rest]))[:5]


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str, timeout: float = 30) -> Dict[str, Any]:
    body = {"model": model, "messages": openai_compat.messages(contents, system), "max_tokens": max(tokens, 1024)}
    return openai_compat.chat(BASE + "/chat/completions", key, body, timeout)


def check_model(key: str, model: str) -> None:
    openai_compat.request(BASE + "/key", key)
