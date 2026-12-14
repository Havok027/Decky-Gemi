"""Utilidades HTTP compartilhadas pelos provedores de IA."""
import os
import ssl
import urllib.error

CA_FILE = "/etc/ssl/certs/ca-certificates.crt"


def ssl_context() -> ssl.SSLContext:
    return ssl.create_default_context(cafile=CA_FILE if os.path.isfile(CA_FILE) else None)


def error_body(err: urllib.error.HTTPError) -> str:
    """Corpo do erro HTTP (lido uma vez e guardado)."""
    if not hasattr(err, "body_text"):
        try:
            err.body_text = err.read().decode("utf-8", "ignore")  # type: ignore[attr-defined]
        except Exception:
            err.body_text = ""  # type: ignore[attr-defined]
    return err.body_text  # type: ignore[attr-defined]
