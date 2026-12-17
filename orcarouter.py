"""OrcaRouter: gateway compatível com a API da OpenAI, usado só pelos modelos `-free` (DeepSeek V4.1 Flash e GLM).

O plano grátis é limitado: sem nunca ter pago, vale uma cota pequena por dia, há teto de tamanho por pedido
(erro 400 `err_free_prompt_cap`) e a conta precisa ter um GitHub antigo vinculado. Por isso fica por último no fallback.
Modalidades: print + texto (DeepSeek V4.1 Flash) ou só texto (GLM). Nunca recebe áudio bruto."""
import json
import time
import urllib.error
from typing import Any, Dict, List

import openai_compat
from openai_compat import error_code  # noqa: F401

BASE = "https://api.orcarouter.ai/v1"
CATALOG = "https://api.orcarouter.ai/api/free-package/public"  # ids grátis do momento (a lista gira)
STATIC = ["deepseek/deepseek-v4.1-flash-1214-free", "deepseek/deepseek-v4.1-flash-free"]  # com print, do melhor para o pior
TEXT = ["z-ai/glm-5.3-flash-free"]  # só texto
DEFAULT_MODEL = STATIC[0]
MODELS = [(m, "best" if i == 0 else "fast") for i, m in enumerate(STATIC)] + [(m, "text") for m in TEXT]
CACHE: Dict[str, Any] = {"at": 0.0, "ids": []}


def live(data: Dict[str, Any]) -> List[str]:
    """Ids `-free` do catálogo público (sem chave)."""
    out = [m.get("free_alias", "") for m in (data.get("data") or {}).get("models", [])]
    return [m for m in out if m.endswith("-free")]


def sees_images(model: str) -> bool:
    return model.startswith("deepseek/deepseek-v4.1")  # o V4.1 Flash tem visão nativa; o GLM aqui é só texto


def _ids() -> List[str]:
    if time.time() - CACHE["at"] > 6 * 3600:
        try:
            CACHE["ids"] = live(openai_compat.request(CATALOG, "", timeout=8))
            CACHE["at"] = time.time()
        except (OSError, ValueError, KeyError, TypeError):
            CACHE["at"] = time.time() - 6 * 3600 + 300  # falhou: usa a lista fixa e tenta em 5 min
    return CACHE["ids"]


def _all() -> List[str]:
    ids = _ids()
    vision = [m for m in STATIC if m in ids] + [m for m in ids if m not in STATIC and sees_images(m)]
    text = [m for m in TEXT if m in ids] + [m for m in ids if m not in TEXT and not sees_images(m)]
    return (vision or list(STATIC)) + (text or list(TEXT))


def options() -> list:
    return [(m, "best" if i == 0 else "fast" if sees_images(m) else "text") for i, m in enumerate(_all())]


def queue(pref: str, image: bool = False) -> List[str]:
    rest = [m for m in _all() if sees_images(m) or not image]
    first = [pref] if sees_images(pref) or not image else []
    return list(dict.fromkeys([*first, *rest]))[:3]


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str, timeout: float = 30) -> Dict[str, Any]:
    body = {"model": model, "messages": openai_compat.messages(contents, system), "max_tokens": max(tokens, 1024)}
    try:
        return openai_compat.chat(BASE + "/chat/completions", key, body, timeout)
    except urllib.error.HTTPError as err:
        if err.code == 400 and "err_free_prompt_cap" in openai_compat.read_body(err):
            raise urllib.error.HTTPError(err.url, 413, "prompt cap", None, None)  # pedido grande demais para o grátis: pula
        raise


def dead_until(body: str, now: float) -> float:
    try:
        meta = (json.loads(body).get("error") or {}).get("metadata") or {}
    except (ValueError, AttributeError):
        meta = {}
    if meta.get("reason") == "err_free_access_denied":
        return now + 6 * 3600  # falta vincular um GitHub antigo ou comprar créditos: não adianta insistir
    secs = meta.get("retry_after_seconds")
    if isinstance(secs, (int, float)) and secs > 0:
        return now + secs + 1  # espera exatamente o tempo informado (a janela zera de uma vez)
    return openai_compat.dead_until(body, now)


def check_model(key: str, model: str) -> None:
    openai_compat.request(BASE + "/models", key)
