"""Lectura de secretos (Secrets Manager) con caché en memoria entre invocaciones."""
import json
import os
import time

import boto3

_CACHE: dict = {}
_LOADED_AT = 0.0
_TTL_SECONDS = 300

# Llaves esperadas en el secreto JSON (ver scripts/set_secrets.py)
KEYS = (
    "shopify_api_key",
    "shopify_api_secret",
    "pey_api_key",
    "pey_webhook_secret",
    "anthropic_api_key",
    "whatsapp_token",
    "whatsapp_verify_token",
    "whatsapp_app_secret",
    "whatsapp_phone_number_id",
    "default_shop",
)


def _load() -> dict:
    global _CACHE, _LOADED_AT
    if _CACHE and time.time() - _LOADED_AT < _TTL_SECONDS:
        return _CACHE
    arn = os.environ.get("SECRET_ARN")
    if not arn:  # pruebas locales
        _CACHE = {k: os.environ.get(k.upper(), "") for k in KEYS}
    else:
        client = boto3.client("secretsmanager")
        raw = client.get_secret_value(SecretId=arn)["SecretString"]
        try:
            _CACHE = json.loads(raw)
        except json.JSONDecodeError:
            _CACHE = {}
    _LOADED_AT = time.time()
    return _CACHE


def secret(name: str, default: str = "") -> str:
    return (_load().get(name) or default).strip()


def public_base_url() -> str:
    return os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")


def share_base_url() -> str:
    """Dirección corta para los links que se comparten (un dominio que reenvía a la API). Si no hay, la de la API."""
    return os.environ.get("SHARE_BASE_URL", "").rstrip("/") or public_base_url()
