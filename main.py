import asyncio
import base64
import importlib
import json
import os
import shutil
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

import decky  # type: ignore

# O Decky carrega o main.py sem incluir a pasta do plugin no sys.path.
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)


def optional(module: str, name: str) -> Any:
    """Recurso isolado: se falhar ao carregar, o chat continua funcionando."""
    try:
        return getattr(importlib.import_module(module), name)()
    except Exception as err:  # qualquer falha só desativa o recurso
        decky.logger.error(f"Módulo {module} indisponível: {err}")
        return None

DEFAULT_MODEL = "gemini-3.8-flash"
# Ordem de troca automática: melhores para jogos primeiro (visão + resposta rápida), depois leves, depois antigos.
MODELS = [
    ("gemini-3.8-flash", "best"), ("gemini-3.7-flash", "best"), ("gemini-3.6-flash", "best"), ("gemini-3.5-flash", "best"),
    ("gemini-3.5-flash-lite", "fast"), ("gemini-3.1-flash-lite", "fast"),
    ("gemini-2.5-flash", "old"), ("gemini-2.5-flash-lite", "old"),
]
MODEL_IDS = [m for m, _ in MODELS]
PROTON_TAIL = ("Also recommend the best Proton version for this game (installed or one to install), given the detected one "
               "and its launch flags, and say it comes from your general knowledge, not live ProtonDB data.")
LANGS = {"pt": "Brazilian Portuguese", "en": "English", "es": "Spanish"}
PERF_TAIL = ("Diagnose the main bottleneck (CPU-bound, GPU-bound, thermal or power limit, memory, or an FPS limiter) from the numbers, "
             "compare with the target FPS and the setup, and suggest concrete changes (resolution/FSR, graphics settings, FPS limit). "
             "ALWAYS state a suggested TDP in watts. If a metric is missing, say so. Keep it short.")
DEAD: Dict[str, float] = {}  # só na memória: modelo -> até quando fica fora da fila (zera ao reiniciar)
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
SYSTEM = ("You are a concise research assistant on a Steam Deck. Answer in the user's "
          "language, in short plain text without Markdown. Say when you are unsure.")
CA_FILE = "/etc/ssl/certs/ca-certificates.crt"


def parse_ini(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for line in text.splitlines():
        name, sep, value = line.strip().partition("=")
        name = name.strip().upper()
        if sep and name in ("GEMINI_API_KEY", "GEMINI_MODEL"):
            out[name] = value.strip().strip("\"'")
    return out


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


def ssl_context() -> ssl.SSLContext:
    return ssl.create_default_context(cafile=CA_FILE if os.path.isfile(CA_FILE) else None)


def check_model(key: str, model: str) -> None:
    req = urllib.request.Request(URL.format(model).split(":generateContent")[0], headers={"x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=20, context=ssl_context()):
        pass


GEN = {"n": 0}  # cada pergunta nova ou parada invalida a anterior
FAST = {"on": True}  # pensamento mínimo; desliga sozinho se o modelo recusar


STYLES = {
    "short": ("[Answer style: SHORT. Be direct and objective, at most 3 short sentences, no preamble.]", 400),
    "long": ("[Answer style: DETAILED. Give a complete explanation with context and step-by-step instructions when useful.]", 2048),
}


def call_gemini(key: str, model: str, contents: list, search: bool, tokens: int = 1024) -> Dict[str, Any]:
    body: Dict[str, Any] = {"systemInstruction": {"parts": [{"text": SYSTEM}]}, "contents": contents}
    if search:
        body["tools"] = [{"google_search": {}}]
    for fast in ((True, False) if FAST["on"] else (False,)):
        if fast:
            body["generationConfig"] = {"thinkingConfig": {"thinkingBudget": 0}, "maxOutputTokens": tokens}
        else:
            body.pop("generationConfig", None)
        req = urllib.request.Request(URL.format(model), data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=60, context=ssl_context()) as res:
                return parse_reply(json.load(res))
        except urllib.error.HTTPError as err:
            if not (fast and err.code == 400):
                raise
            FAST["on"] = False  # o modelo não aceita; tenta sem e lembra
    raise ValueError("sem resposta")


def _body(err: urllib.error.HTTPError) -> str:
    """Corpo do erro HTTP (lido uma vez e guardado)."""
    if not hasattr(err, "body_text"):
        try:
            err.body_text = err.read().decode("utf-8", "ignore")  # type: ignore[attr-defined]
        except Exception:
            err.body_text = ""  # type: ignore[attr-defined]
    return err.body_text  # type: ignore[attr-defined]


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


def start_model(cfg: Dict[str, Any]) -> str:
    """Modelo escolhido primeiro; se estiver sem cota, o próximo da fila que ainda funciona."""
    pref = cfg.get("model", DEFAULT_MODEL)
    if not cfg.get("autoswitch", True):
        return pref
    now = time.time()
    for m in [pref] + [x for x in MODEL_IDS if x != pref]:
        if DEAD.get(m, 0) <= now:
            return m
    return pref


def next_model(current: str) -> str:
    now = time.time()
    return next((m for m in MODEL_IDS if m != current and DEAD.get(m, 0) <= now), "")


def _timed_out(err: BaseException) -> bool:
    reason = getattr(err, "reason", err)
    return isinstance(reason, (TimeoutError, socket.timeout))


def call_retry(*args: Any) -> Dict[str, Any]:
    """Uma nova tentativa nos erros temporários: 500/503 do Google ou falha de rede rápida (não timeout)."""
    try:
        return call_gemini(*args)
    except urllib.error.HTTPError as err:
        if err.code not in (500, 503):
            raise
    except (urllib.error.URLError, ConnectionError, ssl.SSLError) as err:
        if _timed_out(err):
            raise
    time.sleep(2)
    return call_gemini(*args)


class Plugin:
    _recorder = optional("audio", "Recorder")
    _shot = optional("media", "Screenshot")
    _device = optional("device", "Device")
    _metrics = optional("metrics", "Metrics")

    async def get_device(self) -> str:
        return await asyncio.to_thread(self._device.name) if self._device else ""

    async def take_shot(self) -> bool:
        return await self._shot.take() if self._shot else False

    async def shot_preview(self) -> str:
        """PNG do print atual em base64; o frontend reduz para miniatura."""
        return await asyncio.to_thread(self._shot.b64) if self._shot else ""

    async def cancel_ask(self) -> None:
        GEN["n"] += 1

    async def discard_shot(self) -> None:
        if self._shot:
            self._shot.discard()

    async def start_audio(self) -> str:
        if not self._recorder:
            return "MIC|módulo de áudio indisponível"
        return await self._recorder.start()

    async def stop_audio(self) -> float:
        """Segundos gravados; 0 se curto demais, -1 se só houve silêncio."""
        if not self._recorder:
            return 0
        seconds = await self._recorder.stop()
        if seconds >= 0.5 and self._recorder.silent:
            await self._recorder.cancel()
            return -1
        if seconds < 0.5:
            await self._recorder.cancel()
            return 0
        return seconds

    async def play_audio(self, key: int) -> bool:
        try:
            return await self._recorder.play(key) if self._recorder else False
        except OSError as err:
            decky.logger.warning(f"Reprodução: {err}")
            return False

    async def cancel_audio(self) -> None:
        if self._recorder:
            await self._recorder.cancel()

    def _path(self, base: str, name: str) -> str:
        os.makedirs(base, exist_ok=True)
        return os.path.join(base, name)

    def _load(self, path: str, default: Any) -> Any:
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return default

    def _save(self, path: str, data: Any) -> None:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)

    def _cfg(self) -> str:
        return self._path(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")

    def _hist(self) -> str:
        return self._path(decky.DECKY_PLUGIN_RUNTIME_DIR, "history.json")

    async def get_state(self) -> Dict[str, Any]:
        cfg = self._load(self._cfg(), {})
        return {"has_key": bool(cfg.get("key")), "search": cfg.get("search", False),
                "model": cfg.get("model", DEFAULT_MODEL), "style": cfg.get("style", "normal"),
                "models": [{"id": m, "group": g} for m, g in MODELS], "autoswitch": cfg.get("autoswitch", True),
                "history": self._load(self._hist(), [])}

    async def set_style(self, style: str) -> None:
        if style not in ("short", "normal", "long"):
            return
        cfg = self._load(self._cfg(), {})
        cfg["style"] = style
        self._save(self._cfg(), cfg)

    async def set_search(self, on: bool) -> None:
        cfg = self._load(self._cfg(), {})
        cfg["search"] = bool(on)
        self._save(self._cfg(), cfg)

    async def import_key(self, path: str) -> bool:
        try:
            if not path.lower().endswith(".ini") or os.path.getsize(path) > 65536:
                return False
            with open(path, encoding="utf-8-sig") as fh:
                found = parse_ini(fh.read())
        except (OSError, UnicodeError):
            return False
        return self._store(found.get("GEMINI_API_KEY", ""), found.get("GEMINI_MODEL", ""))

    async def set_key(self, key: str) -> bool:
        return self._store(key.strip())

    async def set_model(self, model: str) -> None:
        cfg = self._load(self._cfg(), {})
        cfg["model"] = model
        DEAD.pop(model, None)  # escolha manual: testa de novo
        self._save(self._cfg(), cfg)

    async def set_autoswitch(self, on: bool) -> None:
        cfg = self._load(self._cfg(), {})
        cfg["autoswitch"] = bool(on)
        self._save(self._cfg(), cfg)

    def _store(self, key: str, model: str = "") -> bool:
        if len(key) < 20 or not key.isascii() or any(c.isspace() for c in key):
            return False
        cfg = self._load(self._cfg(), {})
        cfg["key"] = key
        if model:
            cfg["model"] = model
        self._save(self._cfg(), cfg)
        return True

    async def test_key(self) -> str:
        """Confere chave e modelo sem gerar texto. Retorna "" se estiver tudo certo."""
        cfg = self._load(self._cfg(), {})
        if not cfg.get("key"):
            return "NO_KEY"
        try:
            await asyncio.to_thread(check_model, cfg["key"], cfg.get("model", DEFAULT_MODEL))
        except urllib.error.HTTPError as err:
            return {400: "BAD_KEY", 401: "BAD_KEY", 403: "BAD_KEY", 404: "MODEL", 429: "QUOTA"}.get(err.code, "ERR")
        except (urllib.error.URLError, TimeoutError, OSError):
            return "NET"
        return ""

    async def clear_history(self) -> None:
        if self._recorder:
            self._recorder.clips.clear()
        self._save(self._hist(), [])

    async def ask(self, question: str, game: str = "", audio: bool = False, shot: bool = False,
                  thumb: str = "", photo: str = "",
                  spoiler: bool = False, extra: str = "", metrics: int = 0, lang: str = "", appid: str = "",
                  proton: bool = False) -> Dict[str, Any]:
        cfg = self._load(self._cfg(), {})
        if not cfg.get("key"):
            return {"error": "NO_KEY"}
        GEN["n"] += 1
        gen = GEN["n"]
        if metrics and self._metrics:
            block = await self._metrics.sample(max(1, min(int(metrics), 60)), lambda: gen != GEN["n"])
            if block is None:
                return {"error": "CANCELLED"}
            extra = f"[{extra[:1800]}\nMeasured on the device while the user played:\n{block}\n{PERF_TAIL}]"
        history = self._load(self._hist(), [])
        contents = [{"role": "model" if m["role"] == "model" else "user", "parts": [{"text": m["text"]}]}
                    for m in [x for x in history if x["role"] != "system"][-10:]]
        clip = self._recorder.wav() if audio and self._recorder and self._recorder.pcm else b""
        parts = [{"text": question or "Answer what is asked in the attached audio."}]
        if clip:
            parts.append({"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(clip).decode()}})
        directive, tokens = STYLES.get(cfg.get("style", "normal"), ("", 1024))
        if extra:
            parts.insert(0, {"text": extra[:4000]})
        if directive:
            parts.insert(0, {"text": directive})
        if proton and self._metrics:
            info = await asyncio.to_thread(self._metrics.runtime_info, appid)
            parts.insert(0, {"text": f"[{info}\n{PROTON_TAIL}]"})
        if lang in LANGS:
            parts.insert(0, {"text": f"[Reply language: {LANGS[lang]}.]"})
        if spoiler:
            parts.insert(0, {"text": "[Spoiler-free mode: do not reveal story, plot twists or unexplored content; give only gradual hints.]"})
        if game:
            parts.insert(0, {"text": f"[Running game: {game[:120]}. Use it only if the question is about a game.]"})
        image = self._shot.path if shot and self._shot and self._shot.path.is_file() else None
        if image:
            jpeg = photo if 0 < len(photo) <= 2_000_000 and photo.isascii() else ""
            data = jpeg or await asyncio.to_thread(self._shot.b64)  # JPEG leve; PNG só como reserva
            if data:
                parts.append({"inlineData": {"mimeType": "image/jpeg" if jpeg else "image/png", "data": data}})
            else:
                image = None
        contents.append({"role": "user", "parts": parts})
        search = cfg.get("search", False)
        first = model = start_model(cfg)
        auto = cfg.get("autoswitch", True)

        async def attempt(name: str) -> Dict[str, Any]:
            args = (cfg["key"], name, contents)
            try:
                return await asyncio.to_thread(call_retry, *args, search, tokens)
            except urllib.error.HTTPError as err:
                if not (search and err.code in (403, 429)) or "search" not in _body(err).lower():
                    raise
                # Busca fora do plano: responde sem ela, avisa e desliga.
                reply = await asyncio.to_thread(call_retry, *args, False, tokens)
                reply["notice"] = "SEARCH"
                await self.set_search(False)
                return reply

        try:
            while True:
                try:
                    reply = await attempt(model)
                    break
                except urllib.error.HTTPError as err:
                    if err.code not in (404, 429):
                        raise
                    DEAD[model] = dead_until(_body(err), time.time()) if err.code == 429 else float("inf")
                    nxt = next_model(model) if auto else ""
                    decky.logger.warning(f"Gemini {model}: HTTP {err.code}; próximo: {nxt or 'nenhum'}")
                    if not nxt:
                        return {"error": "QUOTA" if err.code == 429 else "MODEL", "model": model, "code": err.code}
                    model = nxt
        except urllib.error.HTTPError as err:
            decky.logger.warning(f"Gemini HTTP {err.code}")
            codes = {400: "BAD_KEY", 401: "BAD_KEY", 403: "BAD_KEY", 404: "MODEL", 429: "QUOTA"}
            return {"error": codes.get(err.code, "ERR"), "code": err.code}
        except (urllib.error.URLError, OSError) as err:
            decky.logger.warning(f"Gemini rede: {err}")
            if _timed_out(err):
                return {"error": "TIMEOUT"}
            net = isinstance(err, (urllib.error.URLError, ConnectionError, ssl.SSLError, socket.gaierror))
            return {"error": "NET" if net else "LOCAL"}
        except ValueError:
            return {"error": "ERR"}
        if gen != GEN["n"]:
            return {"error": "CANCELLED"}  # o usuário parou: nada é salvo nem apagado
        if not reply["text"]:
            return {"error": "EMPTY"}
        switched = {"from": first, "to": model} if model != first else None
        if switched:
            reply["switched"] = switched
        sent = {}
        if clip:
            sent["clip"] = reply["clip"] = self._recorder.keep(clip)
            await self._recorder.cancel()
            question = f"🎤 {question}".strip()
        if image:
            self._shot.discard()  # o arquivo some assim que o envio termina
            question = f"📷 {question}".strip()
            if thumb.startswith("data:image/jpeg;base64,") and len(thumb) <= 40_000:
                sent["thumb"] = thumb
        history += [{"role": "user", "text": question, **sent},
                    *([{"role": "system", "text": "", "sys": switched}] if switched else []),
                    {"role": "model", **{k: v for k, v in reply.items() if k != "clip"}}]
        self._save(self._hist(), history[-40:])
        return reply

    def _migrate(self) -> None:
        """Primeira execução como Decky-Sage: traz chave, configurações e histórico da pasta do Decky-Gemi."""
        try:
            for new_dir, name in ((decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json"), (decky.DECKY_PLUGIN_RUNTIME_DIR, "history.json")):
                new = os.path.join(new_dir, name)
                old = os.path.join(os.path.dirname(new_dir.rstrip("/")), "Decky-Gemi", name)
                if not os.path.exists(new) and os.path.isfile(old):
                    os.makedirs(new_dir, exist_ok=True)
                    shutil.copy2(old, new)
                    decky.logger.info(f"Migrado do Decky-Gemi: {name}")
        except Exception as err:  # a migração nunca impede o plugin de iniciar
            decky.logger.warning(f"Migração do Decky-Gemi falhou: {err}")

    async def _main(self):
        self._migrate()
        if self._shot:
            self._shot.discard()  # sobra de uma sessão anterior
        if self._metrics:
            self._metrics.home = getattr(decky, "DECKY_USER_HOME", "")
        decky.logger.info("Decky-Sage iniciado")

    async def _unload(self):
        await self.cancel_audio()
        await self.discard_shot()
        decky.logger.info("Decky-Sage encerrado")
