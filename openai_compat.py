"""Formato chat/completions (OpenRouter e Groq), com imagem em base64."""
import io
import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from ai_http import ssl_context

AGENT = "Decky-Sage/0.4"  # o agente padrão do urllib é bloqueado pelo Cloudflare do Groq


def messages(contents: list, system: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = [{"role": "system", "content": system}]
    for item in contents:
        text, images = [], []
        for part in item.get("parts", []):
            blob = part.get("inlineData")
            if blob and blob["mimeType"].startswith("audio/"):
                continue  # áudio bruto nunca sai por aqui: só o Gemini o recebe; os demais recebem a transcrição em texto
            if blob and blob["mimeType"].startswith("image/"):
                images.append({"type": "image_url", "image_url": {"url": f"data:{blob['mimeType']};base64,{blob['data']}"}})
            elif part.get("text"):
                text.append(part["text"])
        joined = "\n".join(text)
        content: Any = [{"type": "text", "text": joined}, *images] if images else joined
        out.append({"role": "assistant" if item.get("role") == "model" else "user", "content": content})
    return out


def request(url: str, key: str, body: Optional[dict] = None, timeout: float = 20) -> Dict[str, Any]:
    headers = {"User-Agent": AGENT, "Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=timeout, context=ssl_context()) as res:
        return json.load(res)


def chat(url: str, key: str, body: dict, timeout: float) -> Dict[str, Any]:
    data = request(url, key, body, timeout)
    error = data.get("error")
    if error:  # o OpenRouter às vezes devolve o erro com status 200
        code = error.get("code")
        raise urllib.error.HTTPError(url, code if isinstance(code, int) else 503, "erro", None,
                                     io.BytesIO(json.dumps(error).encode()))
    text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return {"text": re.sub(r"<think>.*?(</think>|$)", "", text, flags=re.S).strip(), "sources": []}


def read_body(err: urllib.error.HTTPError) -> str:
    try:
        return err.read().decode("utf-8", "replace")
    except (OSError, ValueError, AttributeError):
        return ""


def error_code(status: int, body: str) -> str:
    return {401: "BAD_KEY", 403: "BAD_KEY", 402: "QUOTA", 404: "MODEL", 429: "QUOTA",
            500: "BUSY", 502: "BUSY", 503: "BUSY", 529: "BUSY"}.get(status, "ERR")


def dead_until(body: str, now: float) -> float:
    low = body.lower()
    if "per-day" in low or "per day" in low or "(rpd)" in low or "(tpd)" in low:
        return (now // 86400 + 1) * 86400  # cota diária: meia-noite UTC
    return now + 65
