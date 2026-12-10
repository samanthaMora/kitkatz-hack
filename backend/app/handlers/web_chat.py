"""Chat web público: cualquiera platica con la vendedora IA de la tienda y paga con CoDi, sin instalar nada.

GET  /chat[/{shop}]                 -> página del chat
POST /api/chat/{shop}               -> {session, text}: guarda el mensaje y despierta al agente (asíncrono)
GET  /api/chat/{shop}?s=…&after=…   -> mensajes nuevos (sondeo) y concilia el pago pendiente
"""
import json
import logging
import os
import re
import time

import boto3

from .. import agent, config, db, http, notify, payments, shopify, web, webchat

log = logging.getLogger()
_lambda = None

SESSION_RE = re.compile(r"^[A-Za-z0-9-]{16,64}$")
AFTER_RE = re.compile(r"^\d{1,20}$")
MAX_TEXT = 800
MAX_MSGS_PER_SESSION_PER_DAY = int(os.environ.get("MAX_WEB_MSGS_PER_SESSION_PER_DAY", "60"))
MAX_MSGS_PER_IP_PER_DAY = int(os.environ.get("MAX_WEB_MSGS_PER_IP_PER_DAY", "200"))
MAX_MSGS_GLOBAL_PER_DAY = int(os.environ.get("MAX_MSGS_GLOBAL_PER_DAY", "1500"))


def _invoke_worker(payload: dict) -> None:
    global _lambda
    if _lambda is None:
        _lambda = boto3.client("lambda")
    _lambda.invoke(FunctionName=os.environ["AGENT_WORKER_FN"], InvocationType="Event",
                   Payload=json.dumps(payload).encode("utf-8"))


def _shop(event) -> tuple[str, dict]:
    raw = ((event.get("pathParameters") or {}).get("shop") or config.secret("default_shop") or "").strip().lower()
    if raw and "." not in raw:
        raw += ".myshopify.com"
    shop = shopify.valid_shop(raw)
    item = shopify.get_shop(shop)
    if not item:
        raise http.HttpError(404, "Tienda no encontrada", "unknown_shop")
    return shop, item


def _session(value) -> str:
    value = str(value or "")
    if not SESSION_RE.match(value):
        raise http.HttpError(400, "Sesión inválida", "invalid_session")
    return value


def _shop_name(shop: str, item: dict) -> str:
    name = ((item.get("settings") or {}).get("display_name") or item.get("shop_name") or "").strip()
    if name:
        return name
    try:
        name = shopify.shop_info(shop).get("name") or shop
        db.update(item["pk"], item["sk"], {"shop_name": name})
        return name
    except Exception:  # noqa: BLE001
        return shop.split(".")[0]


def _page(event):
    try:
        shop, item = _shop(event)
    except http.HttpError:
        return http.html("<h1>Tienda no encontrada</h1>", 404)
    return http.html(web.chat_page(shop, _shop_name(shop, item)))


def _send(event, shop: str):
    body = http.json_body(event)
    session = _session(body.get("session"))
    text = str(body.get("text") or "").strip()
    if not text:
        raise http.HttpError(400, "Mensaje vacío", "empty")
    text = text[:MAX_TEXT]
    conv = webchat.conversation_id(session)
    today = time.strftime("%Y-%m-%d")
    ip = event.get("requestContext", {}).get("http", {}).get("sourceIp", "?")

    # Límites de uso: protegen el gasto en la API de Claude contra abuso.
    if db.increment(f"RATE#web#{session}#{today}", "RATE", 2 * 86400) > MAX_MSGS_PER_SESSION_PER_DAY or \
            db.increment(f"RATE#webip#{ip}#{today}", "RATE", 2 * 86400) > MAX_MSGS_PER_IP_PER_DAY:
        return http.respond(429, {"error": "Llegamos al límite de mensajes por hoy 🙏 Vuelve mañana."})
    if db.increment(f"RATE#global#{today}", "RATE", 2 * 86400) > MAX_MSGS_GLOBAL_PER_DAY:
        log.error("Se alcanzó el límite global diario de mensajes del agente")
        return http.respond(429, {"error": "La tienda recibió muchos mensajes hoy 🙏 Intenta más tarde."})

    msg_id = webchat.post(conv, "user", text)
    _invoke_worker({"shop": shop, "wa_id": conv, "text": text, "name": "", "channel": agent.CHANNEL_WEB,
                    "message_id": msg_id})
    return http.respond(200, {"ok": True, "id": msg_id})


def _poll(event, shop: str):
    q = http.query(event)
    session = _session(q.get("s"))
    after = q.get("after") or ""
    if after and not AFTER_RE.match(after):
        raise http.HttpError(400, "Parámetro inválido", "invalid_after")
    conv = webchat.conversation_id(session)

    # Si el webhook de pey tarda o se pierde, el propio chat concilia el cobro pendiente.
    state = db.get(f"CONV#{conv}", "STATE") or {}
    draft_id = state.get("current_draft")
    if draft_id and state.get("shop") == shop:
        record = payments.get_payment(shop, payments.KIND_DRAFT, draft_id)
        if record and record.get("status") != payments.PAID and record.get("push_tx_ids"):
            try:
                record = payments.reconcile(shop, record)
            except Exception:  # noqa: BLE001
                log.exception("No se pudo conciliar %s", draft_id)
        if record and record.get("status") == payments.PAID:
            notify.payment_received(record)

    return http.respond(200, {"messages": webchat.since(conv, after)})


@http.safe
def handler(event, context):
    route = http.path(event)
    if route == "/chat" or route.startswith("/chat/"):
        return _page(event)
    shop, _ = _shop(event)
    if http.method(event) == "POST":
        return _send(event, shop)
    return _poll(event, shop)
