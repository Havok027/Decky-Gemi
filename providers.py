"""Registro das IAs. Para adicionar outra: crie o módulo (mesma interface de claude.py) e inclua aqui."""
from typing import Any, Dict, NamedTuple, Tuple

import claude
import gemini


class Provider(NamedTuple):
    id: str
    name: str
    module: Any
    ini_key: str
    ini_model: str
    audio: bool        # aceita áudio na pergunta
    autoswitch: bool   # troca de modelo sozinho (desligado no Claude)
    local: bool = False  # roda no próprio aparelho (CLI), sem chave de API

    @property
    def model_ids(self) -> Tuple[str, ...]:
        return tuple(m for m, _ in self.module.MODELS)


DEFAULT = "google"  # sempre instalado
PROVIDERS: Dict[str, Provider] = {p.id: p for p in (
    Provider("google", "Gemini", gemini, "GEMINI_API_KEY", "GEMINI_MODEL", True, True),
    Provider("claude", "Claude", claude, "", "CLAUDE_MODEL", False, False, True),
)}


def installed(cfg: Dict[str, Any]) -> list:
    return [DEFAULT] + [p for p in cfg.get("installed", []) if p in PROVIDERS and p != DEFAULT]


def current(cfg: Dict[str, Any]) -> Provider:
    pid = cfg.get("provider", DEFAULT)
    return PROVIDERS[pid if pid in installed(cfg) else DEFAULT]


def settings(cfg: Dict[str, Any], prov: Provider) -> Dict[str, Any]:
    """Chave, modelo e busca da IA. O Google fica na raiz (formato das versões antigas)."""
    return cfg if prov.id == DEFAULT else cfg.setdefault(prov.id, {})
