"""Cliente mínimo del API de pey (CoDi). Docs: https://docs.pey.mx

No hay sandbox: todo corre en producción (https://api.pey.mx).
"""
import base64
import hashlib
import hmac
import json
import logging
import time
import urllib.error
import urllib.request

from . import db

log = logging.getLogger()

BASE_URL = "https://api.pey.mx"
QR_CONCEPT_MAX = 40


class PeyError(Exception):
    def __init__(self, status: int, error_type: str, message: str, request_id: str = ""):
        super().__init__(f"pey {status} {error_type}: {message}")
        self.status = status
        self.error_type = error_type
        self.message = message
        self.request_id = request_id


def _request(api_key: str, method: str, path: str, body: dict | None = None) -> dict:
    if not api_key:
        raise PeyError(0, "MISSING_API_KEY", "No hay API key de pey configurada")
    data = json.dumps(body, default=db.json_default).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        BASE_URL + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "codi-shop/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        err = {}
        try:
            err = json.loads(raw).get("error", {})
        except (json.JSONDecodeError, AttributeError):
            pass
        log.warning("pey %s %s -> %s %s", method, path, exc.code, raw[:500])
        raise PeyError(exc.code, err.get("type", "HTTP_ERROR"), err.get("message", raw[:200]), err.get("requestId", "")) from exc


def _clean_metadata(metadata: dict | None) -> dict:
    out = {}
    for k, v in (metadata or {}).items():
        if v is None:
            continue
        out[str(k)[:40]] = str(v)[:500]
    return out


def create_qr(api_key: str, amount: float, concept: str, num_ref: str = "0",
              metadata: dict | None = None, expiration: int = 0) -> dict:
    """POST /codi/qr -> {id, qrString}. Un QR se puede pagar varias veces hasta que expira."""
    body = {
        "amount": round(float(amount), 2),
        "concept": concept[:QR_CONCEPT_MAX],
        "numRef": num_ref,
        "metadata": _clean_metadata(metadata),
    }
    if expiration:
        body["expiration"] = max(360, int(expiration))
    return _request(api_key, "POST", "/codi/qr", body)


def create_push(api_key: str, amount: float, phone: str, concept: str, num_ref: str = "0",
                metadata: dict | None = None, expiration: int = 900) -> dict:
    """POST /codi/pn -> {transactionId, codiId}. Llega como notificación a la app bancaria."""
    body = {
        "amount": round(float(amount), 2),
        "phoneNumber": phone,
        "concept": concept[:QR_CONCEPT_MAX],
        "numRef": num_ref,
        "expiration": max(360, int(expiration)),
        "metadata": _clean_metadata(metadata),
    }
    return _request(api_key, "POST", "/codi/pn", body)


def get_transaction(api_key: str, transaction_id: str) -> dict:
    return _request(api_key, "GET", f"/transaction/{transaction_id}")


def list_qr_payments(api_key: str, qr_id: str) -> list[dict]:
    data = _request(api_key, "GET", f"/transaction/codi/qr/{qr_id}")
    return data.get("items") or data.get("data") or []


def num_ref_from(value) -> str:
    """numRef: 1 a 7 dígitos."""
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    return (digits[-7:] or "0").lstrip("0") or "0"


# --- Webhooks (Standard Webhooks: https://www.standardwebhooks.com) ---------------

class WebhookVerificationError(Exception):
    pass


def _secret_bytes(secret: str) -> bytes:
    s = secret.strip()
    if s.startswith("whsec_"):
        s = s[len("whsec_"):]
    try:
        return base64.b64decode(s, validate=True)
    except (ValueError, base64.binascii.Error):
        return s.encode("utf-8")


def verify_webhook(secret: str, headers: dict, body: bytes, tolerance_seconds: int = 600) -> str:
    """Valida la firma y regresa el webhook-id (llave de idempotencia)."""
    if not secret:
        raise WebhookVerificationError("No hay secreto de webhook configurado")
    msg_id = headers.get("webhook-id", "")
    timestamp = headers.get("webhook-timestamp", "")
    signatures = headers.get("webhook-signature", "")
    if not (msg_id and timestamp and signatures):
        raise WebhookVerificationError("Faltan encabezados de firma")
    try:
        ts = int(timestamp)
    except ValueError as exc:
        raise WebhookVerificationError("Timestamp inválido") from exc
    if abs(time.time() - ts) > tolerance_seconds:
        raise WebhookVerificationError("Timestamp fuera de tolerancia")

    signed = f"{msg_id}.{timestamp}.".encode("utf-8") + body
    expected = base64.b64encode(hmac.new(_secret_bytes(secret), signed, hashlib.sha256).digest()).decode()
    for part in signatures.split():
        version, _, sig = part.partition(",")
        if version == "v1" and hmac.compare_digest(sig, expected):
            return msg_id
    raise WebhookVerificationError("Firma no válida")
