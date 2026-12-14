"""Registro das IAs e ordem de fallback. Todo módulo expõe MODELS, DEFAULT_MODEL, queue, options, call, check_model, error_code e dead_until."""
from typing import Any, Dict, List, NamedTuple

import gemini
import groq
import openrouter


class Provider(NamedTuple):
    id: str
    name: str
    module: Any
    ini_key: str
    ini_model: str
    vision: bool
    audio: bool


DEFAULT = "google"  # sempre instalado
PROVIDERS: Dict[str, Provider] = {p.id: p for p in (
    Provider("google", "Gemini", gemini, "GEMINI_API_KEY", "GEMINI_MODEL", True, True),
    Provider("openrouter", "OpenRouter", openrouter, "OPENROUTER_API_KEY", "OPENROUTER_MODEL", True, False),
    Provider("groq", "Groq", groq, "GROQ_API_KEY", "GROQ_MODEL", False, False),
)}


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
