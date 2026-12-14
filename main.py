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


import claude  # noqa: E402
import claude_setup  # noqa: E402
import providers  # noqa: E402
from ai_http import error_body  # noqa: E402


def optional(module: str, name: str) -> Any:
    """Recurso isolado: se falhar ao carregar, o chat continua funcionando."""
    try:
        return getattr(importlib.import_module(module), name)()
    except Exception as err:  # qualquer falha só desativa o recurso
        decky.logger.error(f"Módulo {module} indisponível: {err}")
        return None

PROTON_TAIL = ("Also recommend the best Proton version for this game (installed or one to install), given the detected one "
               "and its launch flags, and say it comes from your general knowledge, not live ProtonDB data.")
LANGS = {"pt": "Brazilian Portuguese", "en": "English", "es": "Spanish"}
PERF_TAIL = ("Diagnose the main bottleneck (CPU-bound, GPU-bound, thermal or power limit, memory, or an FPS limiter) from the numbers, "
             "compare with the target FPS and the setup, and suggest concrete changes (resolution/FSR, graphics settings, FPS limit). "
             "ALWAYS state a suggested TDP in watts. If a metric is missing, say so. Keep it short.")
DEAD: Dict[str, float] = {}  # só na memória: modelo -> até quando fica fora da fila (zera ao reiniciar)
SYSTEM = ("You are a concise research assistant on a Steam Deck. Answer in the user's "
          "language, in short plain text without Markdown. Say when you are unsure.")


def parse_ini(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for line in text.splitlines():
        name, sep, value = line.strip().partition("=")
        name = name.strip().upper()
        if sep and name in {n for p in providers.PROVIDERS.values() for n in (p.ini_key, p.ini_model) if n}:
            out[name] = value.strip().strip("\"'")
    return out


GEN = {"n": 0}  # cada pergunta nova ou parada invalida a anterior


STYLES = {
    "short": ("[Answer style: SHORT. Be direct and objective, at most 3 short sentences, no preamble.]", 400),
    "long": ("[Answer style: DETAILED. Give a complete explanation with context and step-by-step instructions when useful.]", 2048),
}


def start_model(cfg: Dict[str, Any], prov: providers.Provider) -> str:
    """Modelo escolhido primeiro; se estiver sem cota, o próximo da fila que ainda funciona."""
    pref = providers.settings(cfg, prov).get("model", prov.module.DEFAULT_MODEL)
    if not (prov.autoswitch and cfg.get("autoswitch", True)):
        return pref
    now = time.time()
    for m in [pref] + [x for x in prov.model_ids if x != pref]:
        if DEAD.get(m, 0) <= now:
            return m
    return pref


def next_model(current: str, ids: Any) -> str:
    now = time.time()
    return next((m for m in ids if m != current and DEAD.get(m, 0) <= now), "")


def _timed_out(err: BaseException) -> bool:
    reason = getattr(err, "reason", err)
    return isinstance(reason, (TimeoutError, socket.timeout))


TRANSIENT = (500, 503, 529)  # servidor ocupado: vale tentar de novo ou trocar de modelo


def call_retry(call: Any, *args: Any) -> Dict[str, Any]:
    """Tenta de novo (espera de 2 s e depois 5 s) nos erros temporários: 500/503/529 ou falha de rede rápida (não timeout)."""
    for delay in (2, 5, 0):
        try:
            return call(*args)
        except urllib.error.HTTPError as err:
            if err.code not in TRANSIENT or not delay:
                raise
        except (urllib.error.URLError, ConnectionError, ssl.SSLError) as err:
            if _timed_out(err) or not delay:
                raise
        time.sleep(delay)
    raise ValueError("sem resposta")


class Plugin:
    _recorder = optional("audio", "Recorder")
    _shot = optional("media", "Screenshot")
    _device = optional("device", "Device")
    _metrics = optional("metrics", "Metrics")
    _setup = claude_setup.Setup()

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

    def _home(self) -> str:
        return getattr(decky, "DECKY_USER_HOME", "") or os.path.expanduser("~")

    def _work(self) -> str:
        """Pasta neutra para o CLI não carregar arquivos de contexto de outros projetos."""
        path = os.path.join(decky.DECKY_PLUGIN_RUNTIME_DIR, "claude-work")
        os.makedirs(path, exist_ok=True)
        return path

    def _ready(self, prov: providers.Provider, own: Dict[str, Any]) -> bool:
        if prov.local:
            return claude_setup.find_claude(self._home(), {"PATH": os.environ.get("PATH", "")}) is not None
        return bool(own.get("key"))

    async def claude_status(self) -> Dict[str, Any]:
        return await claude_setup.status(self._home())

    async def claude_install(self) -> bool:
        return await self._setup.install()

    async def claude_login(self) -> bool:
        return await self._setup.login()

    async def claude_login_code(self, code: str) -> bool:
        return await self._setup.submit_code(code)

    async def claude_job(self) -> Dict[str, Any]:
        return self._setup.job()

    async def mango_status(self) -> Dict[str, Any]:
        return await asyncio.to_thread(self._metrics.mango_status) if self._metrics else {"found": False, "cmd": ""}

    async def get_state(self) -> Dict[str, Any]:
        cfg = self._load(self._cfg(), {})
        prov = providers.current(cfg)
        own = providers.settings(cfg, prov)
        have = providers.installed(cfg)
        return {"has_key": self._ready(prov, own), "search": own.get("search", False),
                "model": own.get("model", prov.module.DEFAULT_MODEL), "style": cfg.get("style", "normal"),
                "models": [{"id": m, "group": g} for m, g in prov.module.MODELS], "autoswitch": cfg.get("autoswitch", True),
                "provider": prov.id, "audio_ok": prov.audio,
                "providers": [{"id": p.id, "name": p.name, "installed": p.id in have} for p in providers.PROVIDERS.values()],
                "history": self._load(self._hist(), [])}

    async def set_provider(self, pid: str) -> None:
        cfg = self._load(self._cfg(), {})
        if pid in providers.installed(cfg):
            cfg["provider"] = pid
            self._save(self._cfg(), cfg)

    async def install_provider(self, pid: str) -> bool:
        if pid not in providers.PROVIDERS or pid == providers.DEFAULT:
            return False
        cfg = self._load(self._cfg(), {})
        cfg["installed"] = list(dict.fromkeys([*cfg.get("installed", []), pid]))
        cfg["provider"] = pid
        self._save(self._cfg(), cfg)
        return True

    async def uninstall_provider(self, pid: str) -> bool:
        """Apaga chave, modelo e preferências da IA e volta para o Google."""
        if pid not in providers.PROVIDERS or pid == providers.DEFAULT:
            return False
        GEN["n"] += 1  # descarta uma resposta em andamento
        await self._setup.cancel()
        cfg = self._load(self._cfg(), {})
        cfg.pop(pid, None)
        cfg["installed"] = [p for p in cfg.get("installed", []) if p != pid]
        cfg["provider"] = providers.DEFAULT
        for model in providers.PROVIDERS[pid].model_ids:
            DEAD.pop(model, None)
        self._save(self._cfg(), cfg)
        return True

    async def set_style(self, style: str) -> None:
        if style not in ("short", "normal", "long"):
            return
        cfg = self._load(self._cfg(), {})
        cfg["style"] = style
        self._save(self._cfg(), cfg)

    async def set_search(self, on: bool) -> None:
        cfg = self._load(self._cfg(), {})
        providers.settings(cfg, providers.current(cfg))["search"] = bool(on)
        self._save(self._cfg(), cfg)

    async def import_key(self, path: str) -> bool:
        try:
            if not path.lower().endswith(".ini") or os.path.getsize(path) > 65536:
                return False
            with open(path, encoding="utf-8-sig") as fh:
                found = parse_ini(fh.read())
        except (OSError, UnicodeError):
            return False
        prov = providers.current(self._load(self._cfg(), {}))
        return self._store(found.get(prov.ini_key, ""), found.get(prov.ini_model, ""))

    async def set_key(self, key: str) -> bool:
        return self._store(key.strip())

    async def set_model(self, model: str) -> None:
        cfg = self._load(self._cfg(), {})
        providers.settings(cfg, providers.current(cfg))["model"] = model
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
        own = providers.settings(cfg, providers.current(cfg))
        own["key"] = key
        if model:
            own["model"] = model
        self._save(self._cfg(), cfg)
        return True

    async def test_key(self) -> str:
        """Confere chave e modelo sem gerar texto. Retorna "" se estiver tudo certo."""
        cfg = self._load(self._cfg(), {})
        prov = providers.current(cfg)
        own = providers.settings(cfg, prov)
        if prov.local:
            info = await claude_setup.status(self._home())
            return "" if info["found"] and info["logged_in"] else ("CLAUDE_LOGIN" if info["found"] else "CLAUDE_MISSING")
        if not own.get("key"):
            return "NO_KEY"
        try:
            await asyncio.to_thread(prov.module.check_model, own["key"], own.get("model", prov.module.DEFAULT_MODEL))
        except urllib.error.HTTPError as err:
            return prov.module.error_code(err.code, error_body(err))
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
        prov = providers.current(cfg)
        own = providers.settings(cfg, prov)
        if not prov.local and not own.get("key"):
            return {"error": "NO_KEY"}
        if audio and not prov.audio:
            return {"error": "NOAUDIO"}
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
        search = own.get("search", False)
        first = model = start_model(cfg, prov)
        auto = prov.autoswitch and cfg.get("autoswitch", True)

        async def attempt(name: str) -> Dict[str, Any]:
            if prov.local:
                return await claude.run(contents, search, SYSTEM, name, self._home(), self._work(), lambda: gen != GEN["n"])
            args = (call_retry, prov.module.call, own["key"], name, contents)
            try:
                return await asyncio.to_thread(*args, search, tokens, SYSTEM)
            except urllib.error.HTTPError as err:
                if not (search and prov.module.search_blocked(err.code, error_body(err))):
                    raise
                # Busca fora do plano: responde sem ela, avisa e desliga.
                reply = await asyncio.to_thread(*args, False, tokens, SYSTEM)
                reply["notice"] = "SEARCH"
                await self.set_search(False)
                return reply

        swaps = 0
        try:
            while True:
                try:
                    reply = await attempt(model)
                    break
                except (urllib.error.URLError, OSError) as err:  # HTTPError e timeout também são URLError/OSError
                    code = err.code if isinstance(err, urllib.error.HTTPError) else 0
                    slow = code in TRANSIENT or (not code and _timed_out(err))
                    if code not in (404, 429) and not slow:
                        raise
                    if auto:
                        if slow:
                            DEAD[model] = time.time() + 180  # fora da fila por poucos minutos
                        else:
                            DEAD[model] = prov.module.dead_until(error_body(err), time.time()) if code == 429 else float("inf")
                    swaps += slow
                    nxt = next_model(model, prov.model_ids) if auto and swaps <= 2 else ""
                    decky.logger.warning(f"{prov.name} {model}: {'HTTP ' + str(code) if code else 'timeout'}; próximo: {nxt or 'nenhum'}")
                    if not nxt:
                        if code:
                            return {"error": prov.module.error_code(code, error_body(err)), "model": model, "code": code}
                        return {"error": "TIMEOUT"}
                    model = nxt
        except claude.ClaudeError as err:
            decky.logger.warning(f"Claude local: {err.code} {err.detail}")
            return {"error": err.code}
        except urllib.error.HTTPError as err:
            decky.logger.warning(f"{prov.name} HTTP {err.code}: {error_body(err)[:300]}")
            return {"error": prov.module.error_code(err.code, error_body(err)), "code": err.code}
        except (urllib.error.URLError, OSError) as err:
            decky.logger.warning(f"{prov.name} rede: {err}")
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
        self._setup.home = self._home()
        decky.logger.info("Decky-Sage iniciado")

    async def _unload(self):
        await self._setup.cancel()
        await self.cancel_audio()
        await self.discard_shot()
        decky.logger.info("Decky-Sage encerrado")
