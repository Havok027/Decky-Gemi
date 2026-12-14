"""Provedor Claude (Anthropic) via Messages API. Só biblioteca padrão."""
import json
import urllib.request
from typing import Any, Dict, List

from ai_http import ssl_context

DEFAULT_MODEL = "claude-haiku-5-5"
MODELS = [("claude-haiku-5-5", "fast"), ("claude-sonnet-5-5", "best"), ("claude-opus-5-5", "best")]
URL = "https://api.anthropic.com/v1/messages"
MODEL_URL = "https://api.anthropic.com/v1/models/{}"
THINKING_ROOM = 2048  # o raciocínio também conta em max_tokens


def _headers(key: str) -> Dict[str, str]:
    return {"Content-Type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"}


def to_messages(contents: list) -> List[Dict[str, Any]]:
    """Converte o formato interno (o do Gemini) para o da API do Claude."""
    out: List[Dict[str, Any]] = []
    for item in contents:
        role = "assistant" if item["role"] == "model" else "user"
        blocks: List[Dict[str, Any]] = []
        for part in item["parts"]:
            data = part.get("inlineData")
            if data and data["mimeType"].startswith("image/"):
                blocks.append({"type": "image", "source": {"type": "base64", "media_type": data["mimeType"], "data": data["data"]}})
            elif part.get("text", "").strip():
                blocks.append({"type": "text", "text": part["text"]})
        if blocks and (out or role == "user"):  # a conversa começa pelo usuário
            out.append({"role": role, "content": blocks})
    return out


def parse_reply(blocks: list) -> Dict[str, Any]:
    last = max((i for i, b in enumerate(blocks) if b.get("type") == "web_search_tool_result"), default=-1)
    join = lambda items: "".join(b.get("text", "") for b in items if b.get("type") == "text").strip()
    text = join(blocks[last + 1:]) or join(blocks)  # ignora o "vou pesquisar" antes da busca
    sources: List[Dict[str, str]] = []
    for block in blocks:
        for cite in block.get("citations") or []:
            url = cite.get("url", "")
            if url.startswith("https://") and all(s["url"] != url for s in sources):
                sources.append({"title": cite.get("title") or url, "url": url})
    return {"text": text, "sources": sources[:5]}


def check_model(key: str, model: str) -> None:
    req = urllib.request.Request(MODEL_URL.format(model), headers=_headers(key))
    with urllib.request.urlopen(req, timeout=20, context=ssl_context()):
        pass


def call(key: str, model: str, contents: list, search: bool, tokens: int, system: str) -> Dict[str, Any]:
    body: Dict[str, Any] = {"model": model, "max_tokens": tokens + THINKING_ROOM, "system": system,
                            "messages": to_messages(contents), "output_config": {"effort": "low"}}
    if search:
        body["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]
    blocks: list = []
    for _ in range(3):  # buscas longas podem pausar a resposta (pause_turn)
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=_headers(key))
        with urllib.request.urlopen(req, timeout=90, context=ssl_context()) as res:
            data = json.load(res)
        blocks += data.get("content") or []
        if data.get("stop_reason") != "pause_turn":
            break
        body["messages"] = body["messages"] + [{"role": "assistant", "content": data["content"]}]
    return parse_reply(blocks)


def error_code(status: int, body: str) -> str:
    if status == 402 or "credit balance" in body.lower():
        return "CREDIT"
    return {401: "BAD_KEY", 403: "BAD_KEY", 404: "MODEL", 429: "QUOTA"}.get(status, "ERR")


def search_blocked(status: int, body: str) -> bool:
    return status in (400, 403) and "web search" in body.lower().replace("_", " ")


def dead_until(body: str, now: float) -> float:
    return now + 65
