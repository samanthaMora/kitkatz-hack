"""Webhook de pey: un pago CoDi fue recibido -> se marca el pedido como pagado en Shopify."""
import logging

from .. import agent, db, http, payments, pey, shopify, whatsapp

log = logging.getLogger()

PAYMENT_EVENTS = {"codi.qr.payment_received", "codi.pn.payment_received"}


def _money(amount) -> str:
    return f"${float(amount):,.2f} MXN"


def handler(event, context):
    shop = (event.get("pathParameters") or {}).get("shop", "")
    try:
        shop = shopify.valid_shop(shop)
    except http.HttpError:
        return http.respond(404, {"error": "tienda desconocida"})

    body = http.raw_body(event)
    _, webhook_secret = payments.pey_credentials(shop)
    try:
        webhook_id = pey.verify_webhook(webhook_secret, http.headers(event), body)
    except pey.WebhookVerificationError as exc:
        log.warning("Webhook de pey rechazado para %s: %s", shop, exc)
        return http.respond(401, {"error": "firma inválida"})

    if not db.claim_once("pey", webhook_id):
        return http.respond(200, {"ok": True, "duplicate": True})

    try:
        payload = http.json_body(event)
        if payload.get("type") not in PAYMENT_EVENTS:
            log.info("Evento de pey ignorado: %s", payload.get("type"))
            return http.respond(200, {"ok": True, "ignored": True})

        record = payments.handle_payment_received(shop, payload)
    except Exception:  # noqa: BLE001 - se libera la llave para que pey reintente
        log.exception("Error procesando webhook de pey %s", webhook_id)
        db.release_claim("pey", webhook_id)
        return http.respond(500, {"error": "retry"})

    # El pago ya quedó registrado: avisar al cliente es "best effort" y nunca provoca reintentos.
    if record and record.get("channel") == "whatsapp" and record.get("conversation"):
        _notify_whatsapp(record)
    return http.respond(200, {"ok": True})


def _notify_whatsapp(record: dict) -> None:
    wa_id = record["conversation"]
    try:
        agent.add_conversation_event(
            wa_id, f"El cliente pagó con CoDi. Pedido {record.get('order_name')} confirmado y pagado; ya se le avisó."
        )
        whatsapp.send_text(
            wa_id,
            f"✅ *¡Pago recibido!* Gracias por tu compra.\n"
            f"Tu pedido *{record.get('order_name')}* por {_money(record['amount'])} está confirmado. "
            f"Te avisaremos cuando vaya en camino 📦",
        )
    except Exception:  # noqa: BLE001
        log.exception("No se pudo avisar por WhatsApp del pago de %s", record.get("name"))
