"""Webhooks de Shopify (firmados con HMAC)."""
import logging

from .. import db, http, payments, shopify

log = logging.getLogger()


def handler(event, context):
    body = http.raw_body(event)
    h = http.headers(event)
    if not shopify.verify_webhook_hmac(body, h.get("x-shopify-hmac-sha256", "")):
        return http.respond(401, {"error": "hmac inválido"})

    topic = h.get("x-shopify-topic", "")
    shop = h.get("x-shopify-shop-domain", "")
    webhook_id = h.get("x-shopify-webhook-id") or h.get("x-shopify-event-id", "")
    if webhook_id and not db.claim_once("shopify", webhook_id):
        return http.respond(200, {"ok": True, "duplicate": True})

    try:
        payload = http.json_body(event)
        if topic == "orders/create":
            if payments.is_codi_gateway(payload.get("payment_gateway_names")):
                # Pre-generamos el cobro (QR, o etiqueta de pago al recibir) para que todo cargue al instante.
                payments.ensure_order_payment(shop, payload["admin_graphql_api_id"])
        elif topic == "app/uninstalled":
            db.update(f"SHOP#{shop}", "META", {"access_token": "", "uninstalled": True})
        # customers/data_request, customers/redact, shop/redact: no guardamos datos personales
        # de clientes (solo los últimos 4 dígitos del celular), así que basta con confirmar.
    except Exception:  # noqa: BLE001
        log.exception("Error procesando webhook %s de %s", topic, shop)
        if webhook_id:
            db.release_claim("shopify", webhook_id)
        return http.respond(500, {"error": "retry"})
    return http.respond(200, {"ok": True})
