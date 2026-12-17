"""Registro das IAs e ordem de fallback. Todo módulo expõe MODELS, DEFAULT_MODEL, queue, options, call, check_model, error_code e dead_until."""
from typing import Any, Dict, List, NamedTuple

import gemini
import groq
import openrouter
import orcarouter


class Provider(NamedTuple):
    """Tudo o que a interface precisa saber de uma IA. Para adicionar outra: um módulo e uma entrada abaixo."""
    id: str
    name: str
    tab: str
    module: Any
    ini_key: str
    ini_model: str
    key_url: str
    desc: Dict[str, str]
    help: Dict[str, str]
    vision: bool = False
    audio: bool = False
    search: bool = False   # busca na web própria
    privacy: bool = True   # mostra o aviso de dados do plano grátis


def steps(site: str, action: str) -> Dict[str, str]:
    """Passo a passo padrão para criar a chave."""
    return {
        "pt": f"Como obter a chave:\n1. Toque em Obter chave e entre no {site}.\n2. Toque em {action}.\n3. Copie a chave.\n4. Volte aqui e cole no campo abaixo.",
        "en": f"How to get a key:\n1. Tap Get key and sign in to {site}.\n2. Tap {action}.\n3. Copy the key.\n4. Come back and paste it below.",
        "es": f"Cómo obtener la clave:\n1. Toca Obtener clave e inicia sesión en {site}.\n2. Toca {action}.\n3. Copia la clave.\n4. Vuelve aquí y pégala abajo.",
    }


DEFAULT = "google"  # sempre instalado
PROVIDERS: Dict[str, Provider] = {p.id: p for p in (
    Provider("google", "Gemini", "Google", gemini, "GEMINI_API_KEY", "GEMINI_MODEL",
             "https://aistudio.google.com/apikey",
             {"pt": "Texto, print e áudio.", "en": "Text, screenshots and audio.", "es": "Texto, capturas y audio."},
             steps("Google AI Studio", "Create API key"), vision=True, audio=True, search=True),
    Provider("openrouter", "OpenRouter", "OpenRouter", openrouter, "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
             "https://openrouter.ai/settings/keys",
             {"pt": "Texto e print, só modelos grátis. Sem áudio.", "en": "Text and screenshots, free models only. No audio.", "es": "Texto y capturas, solo modelos gratis. Sin audio."},
             steps("OpenRouter", "Create Key"), vision=True),
    Provider("groq", "Groq", "Groq", groq, "GROQ_API_KEY", "GROQ_MODEL",
             "https://console.groq.com/keys",
             {"pt": "Texto, resposta muito rápida. Transcreve áudio (Whisper).", "en": "Text, very fast replies. Transcribes audio (Whisper).", "es": "Texto, respuesta muy rápida. Transcribe audio (Whisper)."},
             steps("Groq Console", "Create API Key")),
    Provider("orcarouter", "OrcaRouter", "OrcaRouter", orcarouter, "ORCAROUTER_API_KEY", "ORCAROUTER_MODEL",
             "https://www.orcarouter.ai/register",
             {"pt": "DeepSeek V4.1 Flash grátis (texto e print). Cota pequena, por isso fica por último.",
              "en": "Free DeepSeek V4.1 Flash (text and screenshots). Small quota, so it goes last.",
              "es": "DeepSeek V4.1 Flash gratis (texto y capturas). Cuota pequeña, por eso va al final."},
             steps("OrcaRouter", "Get API key"), vision=True),
)}


def public(prov: Provider) -> Dict[str, Any]:
    """Dados da IA enviados à interface."""
    return {k: getattr(prov, k) for k in ("id", "name", "tab", "key_url", "desc", "help", "search", "privacy")}


def installed(cfg: Dict[str, Any]) -> List[str]:
    return [DEFAULT] + [p for p in cfg.get("installed", []) if p in PROVIDERS and p != DEFAULT]


def order(cfg: Dict[str, Any]) -> List[str]:
    have = installed(cfg)
    chosen = [p for p in dict.fromkeys(cfg.get("order", [])) if p in have]
    return chosen + [p for p in PROVIDERS if p in have and p not in chosen]


def current(cfg: Dict[str, Any]) -> Provider:
    pid = cfg.get("provider", DEFAULT)
    return PROVIDERS[pid if pid in installed(cfg) else DEFAULT]


def settings(cfg: Dict[str, Any], prov: Provider) -> Dict[str, Any]:
    """Chave e modelo da IA. O Google fica na raiz (formato das versões antigas)."""
    return cfg if prov.id == DEFAULT else cfg.setdefault(prov.id, {})


def model_of(cfg: Dict[str, Any], prov: Provider) -> str:
    return settings(cfg, prov).get("model") or prov.module.DEFAULT_MODEL
