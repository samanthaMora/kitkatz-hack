"""Webhooks de WhatsApp (Meta Cloud API y Twilio): validan, responden rápido y delegan al agente.

/webhooks/whatsapp -> Meta     /webhooks/twilio -> Twilio
"""
import json
import logging
import os
import time
import urllib.parse

import boto3

from .. import config, db, http, whatsapp

log = logging.getLogger()
_lambda = None

MAX_MSGS_PER_NUMBER_PER_DAY = int(os.environ.get("MAX_MSGS_PER_NUMBER_PER_DAY", "80"))
MAX_MSGS_GLOBAL_PER_DAY = int(os.environ.get("MAX_MSGS_GLOBAL_PER_DAY", "1500"))


def _invoke_worker(payload: dict) -> None:
    global _lambda
    if _lambda is None:
        _lambda = boto3.client("lambda")
    _lambda.invoke(
        FunctionName=os.environ["AGENT_WORKER_FN"],
        InvocationType="Event",
        Payload=json.dumps(payload).encode("utf-8"),
    )


def _shop_for(phone_number_id: str) -> str:
    mapped = db.get(f"WAPHONE#{phone_number_id}", "SHOP")
    return (mapped or {}).get("shop") or config.secret("default_shop")


def _accept(wa_id: str, text: str, name: str, sender: str, message_id: str) -> None:
    """Aplica límites de uso y manda el mensaje al agente (Lambda asíncrona)."""
    # Límites de uso: protegen el gasto en la API de Claude contra spam.
    today = time.strftime("%Y-%m-%d")
    if db.increment(f"RATE#wa#{wa_id}#{today}", "RATE", 2 * 86400) > MAX_MSGS_PER_NUMBER_PER_DAY:
        if db.claim_once("ratelimit-notice", f"{wa_id}#{today}"):
            whatsapp.send_text(wa_id, "Llegamos al límite de mensajes por hoy 🙏 Mañana con gusto te sigo atendiendo.", sender)
        return
    if db.increment(f"RATE#global#{today}", "RATE", 2 * 86400) > MAX_MSGS_GLOBAL_PER_DAY:
        log.error("Se alcanzó el límite global diario de mensajes del agente")
        return
    whatsapp.mark_read_and_typing(message_id, sender)
    _invoke_worker({
        "shop": _shop_for(sender),
        "wa_id": wa_id,
        "text": text,
        "name": name,
        "phone_number_id": sender,
        "message_id": message_id,
    })


ONLY_TEXT = "Por ahora solo puedo leer mensajes de texto 🙏 ¿Me lo escribes?"


def handler(event, context):
    if http.path(event).rstrip("/").endswith("/twilio"):
        return _twilio(event)
    return _meta(event)


def _twilio(event):
    params = {k: v[0] for k, v in urllib.parse.parse_qs(http.raw_body(event).decode("utf-8"), keep_blank_values=True).items()}
    headers = http.headers(event)
    url = f"https://{headers.get('host', '')}{event.get('rawPath', '')}"
    if event.get("rawQueryString"):
        url += "?" + event["rawQueryString"]
    if not whatsapp.verify_twilio_signature(url, params, headers.get("x-twilio-signature", "")):
        return http.text("invalid signature", 401)

    sid = params.get("MessageSid") or params.get("SmsMessageSid", "")
    sender = params.get("To", "")
    wa_id = params.get("WaId") or "".join(ch for ch in params.get("From", "") if ch.isdigit())
    if sid and wa_id and db.claim_once("wamsg", sid, ttl_seconds=2 * 24 * 3600):
        text = (params.get("Body") or params.get("ButtonText") or "").strip()
        if text:
            _accept(wa_id, text, params.get("ProfileName", ""), sender, sid)
        elif params.get("NumMedia", "0") != "0":
            whatsapp.send_text(wa_id, ONLY_TEXT, sender)
    # TwiML vacío: las respuestas se mandan después, desde el agente.
    return {"statusCode": 200, "headers": {"content-type": "text/xml"}, "body": "<Response></Response>"}


def _meta(event):
    if http.method(event) == "GET":
        q = http.query(event)
        if q.get("hub.mode") == "subscribe" and q.get("hub.verify_token") == config.secret("whatsapp_verify_token"):
            return http.text(q.get("hub.challenge", ""))
        return http.text("forbidden", 403)

    body = http.raw_body(event)
    if not whatsapp.verify_signature(body, http.headers(event).get("x-hub-signature-256", "")):
        return http.text("invalid signature", 401)

    payload = http.json_body(event)
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            phone_number_id = value.get("metadata", {}).get("phone_number_id", "")
            names = {c.get("wa_id"): c.get("profile", {}).get("name", "") for c in value.get("contacts", [])}
            for st in value.get("statuses", []):
                # Meta acepta el envío y avisa después si no se pudo entregar.
                if st.get("status") == "failed":
                    log.error("WhatsApp no entregó un mensaje a …%s: %s", str(st.get("recipient_id", ""))[-4:],
                              [(e.get("code"), e.get("title"), (e.get("error_data") or {}).get("details")) for e in st.get("errors", [])])
                else:
                    log.info("WhatsApp estado %s para …%s", st.get("status"), str(st.get("recipient_id", ""))[-4:])
            for msg in value.get("messages", []):
                if not db.claim_once("wamsg", msg["id"], ttl_seconds=2 * 24 * 3600):
                    continue
                wa_id = msg.get("from", "")
                if msg.get("type") == "text":
                    text = msg["text"]["body"]
                elif msg.get("type") == "button":
                    text = msg["button"].get("text", "")
                elif msg.get("type") == "interactive":
                    inter = msg["interactive"]
                    text = (inter.get("button_reply") or inter.get("list_reply") or {}).get("title", "")
                else:
                    whatsapp.send_text(wa_id, ONLY_TEXT, phone_number_id)
                    continue
                _accept(wa_id, text, names.get(wa_id, ""), phone_number_id, msg["id"])
    return http.respond(200, {"ok": True})
