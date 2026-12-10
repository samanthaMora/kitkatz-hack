"""Webhook de pey: un pago CoDi fue recibido -> se marca el pedido como pagado en Shopify."""
import logging

from .. import db, http, notify, payments, pey, shopify

log = logging.getLogger()

PAYMENT_EVENTS = {"codi.qr.payment_received", "codi.pn.payment_received"}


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
    notify.payment_received(record)
    return http.respond(200, {"ok": True})
