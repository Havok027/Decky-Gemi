"""OpenRouter: só modelos gratuitos. A lista com visão vem da API pública (cache de 6 h)."""
import time
from typing import Any, Dict, List

import openai_compat
from openai_compat import dead_until, error_code  # noqa: F401

BASE = "https://openrouter.ai/api/v1"
FREE = "openrouter/free"  # roteador que sorteia um modelo grátis: imprevisível, fica por último
STATIC = ["nvidia/nemotron-3.5-super-vl:free", "google/gemma-4-31b-it:free", "google/gemma-4-26b-a4b-it:free"]  # do melhor para o pior
DEFAULT_MODEL = STATIC[0]
MODELS = [(m, "best" if i == 0 else "fast") for i, m in enumerate(STATIC)] + [(FREE, "auto")]
CACHE: Dict[str, Any] = {"at": 0.0, "ids": []}


def free_vision(data: Dict[str, Any]) -> List[str]:
    return [m["id"] for m in data.get("data", [])
            if m.get("id", "").endswith(":free") and not any(x in m["id"] for x in ("safety", "guard"))
            and "image" in (m.get("architecture") or {}).get("input_modalities", [])]


def ranked(ids: List[str]) -> List[str]:
    """Conhecidos na ordem de prioridade, depois os novos na ordem da API. O roteador sorteador nunca entra aqui."""
    return [m for m in STATIC if m in ids] + [m for m in ids if m not in STATIC and m != FREE]


def options() -> list:
    ids = ranked(CACHE["ids"])
    return [(m, "best" if i == 0 else "fast") for i, m in enumerate(ids)] + [(FREE, "auto")] if ids else MODELS


def queue(pref: str) -> List[str]:
    if time.time() - CACHE["at"] > 6 * 3600:
        try:
            CACHE["ids"] = free_vision(openai_compat.request(BASE + "/models", "", timeout=8))
            CACHE["at"] = time.time()
        except (OSError, ValueError, KeyError, TypeError):
            CACHE["at"] = time.time() - 6 * 3600 + 300  # falhou: usa a lista fixa e tenta em 5 min
    rest = ranked(CACHE["ids"]) or list(STATIC)
    if pref == FREE:  # escolha manual do usuário: vale primeiro
        return [FREE, *rest[:4]]
    return list(dict.fromkeys([pref, *rest]))[:4] + [FREE]


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str, timeout: float = 30) -> Dict[str, Any]:
    body = {"model": model, "messages": openai_compat.messages(contents, system), "max_tokens": max(tokens, 1024)}
    return openai_compat.chat(BASE + "/chat/completions", key, body, timeout)


def check_model(key: str, model: str) -> None:
    openai_compat.request(BASE + "/key", key)
