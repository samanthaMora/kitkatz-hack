"""Envío de mensajes de WhatsApp y validación de webhooks.

Dos proveedores, misma interfaz (send_text / send_image):
- Twilio (si hay twilio_account_sid): sandbox o número propio, sin cuenta de Meta.
- WhatsApp Cloud API de Meta (si hay whatsapp_token).

El resto del sistema identifica a cada cliente por su wa_id (solo dígitos, p. ej. 5215512345678).
"""
import base64
import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from . import config, db

log = logging.getLogger()

GRAPH_URL = "https://graph.facebook.com/v23.0"
TWILIO_URL = "https://api.twilio.com/2010-04-01"
MAX_TEXT = 4000
TWILIO_MAX_TEXT = 1500  # WhatsApp vía Twilio corta en 1600 caracteres


def provider() -> str:
    if config.secret("twilio_account_sid"):
        return "twilio"
    if config.secret("whatsapp_token"):
        return "meta"
    return ""


def is_configured() -> bool:
    return bool(provider())


# --- Meta (WhatsApp Cloud API) -----------------------------------------------------

def verify_signature(body: bytes, header: str) -> bool:
    secret = config.secret("whatsapp_app_secret")
    if not secret:
        log.warning("whatsapp_app_secret vacío: no se puede validar la firma")
        return False
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header or "")


def to_send_number(wa_id: str) -> str:
    """En México, WhatsApp entrega '521XXXXXXXXXX' pero el envío funciona con '52XXXXXXXXXX'."""
    if wa_id.startswith("521") and len(wa_id) == 13:
        return "52" + wa_id[3:]
    return wa_id


def _meta_post(payload: dict, phone_number_id: str | None = None) -> dict:
    pnid = phone_number_id or config.secret("whatsapp_phone_number_id")
    req = urllib.request.Request(
        f"{GRAPH_URL}/{pnid}/messages",
        data=json.dumps(payload, default=db.json_default).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {config.secret('whatsapp_token')}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read() or b"{}")
            if payload.get("to"):
                log.info("WhatsApp %s aceptado para …%s", payload.get("type"), str(payload["to"])[-4:])
            return data
    except urllib.error.HTTPError as exc:
        log.error("WhatsApp %s -> %s %s", payload.get("type"), exc.code, exc.read().decode("utf-8", "replace")[:500])
        return {}


# --- Twilio -------------------------------------------------------------------------

def verify_twilio_signature(url: str, params: dict, signature: str) -> bool:
    """X-Twilio-Signature: base64(HMAC-SHA1(auth_token, url + claves ordenadas con su valor))."""
    token = config.secret("twilio_auth_token")
    if not token:
        log.warning("twilio_auth_token vacío: no se puede validar la firma")
        return False
    data = url + "".join(k + params[k] for k in sorted(params))
    expected = base64.b64encode(hmac.new(token.encode(), data.encode("utf-8"), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(expected, signature or "")


def _twilio_address(number: str) -> str:
    number = (number or "").strip()
    if number.startswith("whatsapp:"):
        return number
    return "whatsapp:+" + "".join(ch for ch in number if ch.isdigit())


def _twilio_send(to: str, sender: str | None, body: str = "", media_url: str = "") -> dict:
    sid = config.secret("twilio_account_sid")
    fields = {
        "From": _twilio_address(sender or config.secret("twilio_whatsapp_from")),
        "To": _twilio_address(to),
    }
    if body:
        fields["Body"] = body
    if media_url:
        fields["MediaUrl"] = media_url
    auth = base64.b64encode(f"{sid}:{config.secret('twilio_auth_token')}".encode()).decode()
    req = urllib.request.Request(
        f"{TWILIO_URL}/Accounts/{sid}/Messages.json",
        data=urllib.parse.urlencode(fields).encode("utf-8"),
        method="POST",
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        log.error("Twilio -> %s %s", exc.code, exc.read().decode("utf-8", "replace")[:500])
        return {}


def chunks(text: str, size: int) -> list[str]:
    """Parte textos largos por renglones, sin cortar palabras."""
    parts, current = [], ""
    for line in text.split("\n"):
        while len(line) > size:
            if current:
                parts.append(current)
                current = ""
            cut = line.rfind(" ", 0, size)
            cut = cut if cut > 0 else size
            parts.append(line[:cut])
            line = line[cut:].lstrip()
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > size:
            parts.append(current)
            current = line
        else:
            current = candidate
    if current.strip():
        parts.append(current)
    return [p for p in parts if p.strip()]


# --- Interfaz común -----------------------------------------------------------------
# `sender`: el phone_number_id (Meta) o la dirección "whatsapp:+1415…" que recibió el mensaje (Twilio).

def send_text(to: str, body: str, sender: str | None = None) -> dict:
    body = (body or "").strip()
    if not body:
        return {}
    if provider() == "twilio":
        result = {}
        for part in chunks(body, TWILIO_MAX_TEXT):
            result = _twilio_send(to, sender, body=part)
        return result
    return _meta_post({
        "messaging_product": "whatsapp",
        "to": to_send_number(to),
        "type": "text",
        "text": {"body": body[:MAX_TEXT], "preview_url": False},
    }, sender)


def send_image(to: str, image_url: str, caption: str = "", sender: str | None = None) -> dict:
    if provider() == "twilio":
        return _twilio_send(to, sender, body=caption[:TWILIO_MAX_TEXT], media_url=image_url)
    return _meta_post({
        "messaging_product": "whatsapp",
        "to": to_send_number(to),
        "type": "image",
        "image": {"link": image_url, "caption": caption[:1000]},
    }, sender)


def mark_read_and_typing(message_id: str, sender: str | None = None) -> None:
    if provider() == "meta":
        _meta_post({
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
            "typing_indicator": {"type": "text"},
        }, sender)
