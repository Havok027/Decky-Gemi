"""Provedor Google (Gemini): o padrão do plugin."""
import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

from ai_http import ssl_context

DEFAULT_MODEL = "gemini-3.8-flash"
# Ordem de troca automática: melhores para jogos primeiro (visão + resposta rápida), depois leves, depois antigos.
MODELS = [
    ("gemini-3.8-flash", "best"), ("gemini-3.7-flash", "best"), ("gemini-3.6-flash", "best"), ("gemini-3.5-flash", "best"),
    ("gemini-3.5-flash-lite", "fast"), ("gemini-3.1-flash-lite", "fast"),
    ("gemini-2.5-flash", "old"), ("gemini-2.5-flash-lite", "old"),
]
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
def options() -> list:
    return MODELS


def queue(pref: str, image: bool = False) -> list:
    return list(dict.fromkeys([pref, *(m for m, _ in MODELS)]))


NOFAST: set = set()  # modelos que recusaram o pensamento mínimo (lembrado por modelo)
TIMEOUT = 30


def parse_reply(data: Dict[str, Any]) -> Dict[str, Any]:
    cand = (data.get("candidates") or [{}])[0]
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    sources: List[Dict[str, str]] = []
    for chunk in (cand.get("groundingMetadata") or {}).get("groundingChunks") or []:
        web = chunk.get("web") or {}
        url = web.get("uri", "")
        if url.startswith("https://") and all(s["url"] != url for s in sources):
            sources.append({"title": web.get("title") or url, "url": url})
    return {"text": text, "sources": sources[:5]}


def check_model(key: str, model: str) -> None:
    req = urllib.request.Request(URL.format(model).split(":generateContent")[0], headers={"x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=20, context=ssl_context()):
        pass


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str, timeout: float = TIMEOUT) -> Dict[str, Any]:
    body: Dict[str, Any] = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents}
    if search:
        body["tools"] = [{"google_search": {}}]
    fell_back = False
    for fast in ((False,) if model in NOFAST else (True, False)):
        if fast:
            body["generationConfig"] = {"thinkingConfig": {"thinkingBudget": 0}, "maxOutputTokens": tokens}
        else:
            body.pop("generationConfig", None)
        req = urllib.request.Request(URL.format(model), data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as res:
                reply = parse_reply(json.load(res))
        except urllib.error.HTTPError as err:
            if not (fast and err.code == 400):
                raise
            fell_back = True  # o modelo não aceitou o pensamento mínimo; tenta sem
            continue
        if fell_back:
            NOFAST.add(model)  # lembrado por modelo: as próximas perguntas já vão direto, sem repetir a requisição
        return reply
    raise ValueError("sem resposta")


def error_code(status: int, body: str) -> str:
    return {400: "BAD_KEY", 401: "BAD_KEY", 403: "BAD_KEY", 404: "MODEL", 429: "QUOTA", 500: "BUSY", 503: "BUSY", 529: "BUSY"}.get(status, "ERR")


def search_blocked(status: int, body: str) -> bool:
    return status in (403, 429) and "search" in body.lower()


def pacific_midnight(now: float) -> float:
    """Próxima meia-noite do Pacífico, quando a cota diária do Google zera."""
    try:
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo
        local = datetime.fromtimestamp(now, ZoneInfo("America/Los_Angeles"))
        return (local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    except Exception:
        return ((now + 8 * 3600) // 86400 + 1) * 86400 - 8 * 3600


def dead_until(body: str, now: float) -> float:
    low = body.lower()
    if "perday" in low or "per day" in low or "limit: 0" in low:
        return pacific_midnight(now)
    if "perminute" in low or "per minute" in low:
        return now + 65
    return now + 600
