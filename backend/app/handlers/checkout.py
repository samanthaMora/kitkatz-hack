"""API para la extensión de la página de "Gracias" del checkout de Shopify.

POST /api/checkout/payment  {order_id}         -> crea/obtiene el QR CoDi del pedido
POST /api/checkout/push     {order_id, phone}  -> envía la solicitud de cobro a la app bancaria
POST /api/checkout/cod-phone {order_id, phone} -> pago al recibir: celular al que llegará el cobro en la puerta
GET  /api/checkout/status?order_id=...         -> estado (la extensión hace polling)
"""
import time

from .. import db, http, payments, pey, shopify
from ..http import HttpError


def _auth(event) -> str:
    claims = shopify.verify_session_token(http.bearer_token(event))
    shop = claims["shop"]
    shopify.access_token(shop)  # valida que la app esté instalada
    return shop


def _order_id(value) -> str:
    value = str(value or "").strip()
    if not value:
        raise HttpError(400, "Falta order_id", "missing_order_id")
    return shopify.order_gid(shopify.numeric_id(value))


@http.safe
def handler(event, context):
    if http.method(event) == "OPTIONS":
        return http.respond(204)
    shop = _auth(event)
    route = http.path(event).rsplit("/", 1)[-1]

    if route == "payment":
        gid = _order_id(http.json_body(event).get("order_id"))
        # Justo después del checkout el pedido puede tardar unos segundos en existir.
        record = None
        for attempt in range(4):
            try:
                record = payments.ensure_order_payment(shop, gid)
                if record is not None:
                    break
                return http.respond(200, {"applicable": False})
            except pey.PeyError as exc:
                raise HttpError(502, f"No se pudo generar el cobro CoDi: {exc.message}", "pey_error") from exc
            except (payments.OrderNotReady, shopify.ShopifyGraphQLError):
                if attempt == 3:
                    return http.respond(202, {"applicable": True, "pending": True})
            time.sleep(1.2)
        if record is None:
            return http.respond(202, {"applicable": True, "pending": True})
        return http.respond(200, {"applicable": True, "payment": payments.public_view(record)})

    if route == "push":
        body = http.json_body(event)
        gid = _order_id(body.get("order_id"))
        if not payments.get_payment(shop, payments.KIND_ORDER, gid):
            raise HttpError(404, "Cobro no encontrado", "not_found")
        try:
            record = payments.send_push(shop, payments.KIND_ORDER, gid, body.get("phone", ""))
        except ValueError as exc:
            raise HttpError(400, str(exc), "invalid_phone") from exc
        except pey.PeyError as exc:
            raise HttpError(502, f"pey: {exc.message}", "pey_error") from exc
        return http.respond(200, {"payment": payments.public_view(record)})

    if route == "cod-phone":
        # Pago al recibir: el cliente deja el celular al que le llegará el cobro cuando llegue su paquete.
        body = http.json_body(event)
        gid = _order_id(body.get("order_id"))
        record = payments.get_payment(shop, payments.KIND_ORDER, gid)
        if not record or record.get("mode") != "cod":
            raise HttpError(404, "Cobro no encontrado", "not_found")
        phone = payments.normalize_mx_phone(body.get("phone", ""))
        if not phone:
            raise HttpError(400, "El celular debe tener 10 dígitos", "invalid_phone")
        if record.get("status") != payments.PAID:
            db.update(record["pk"], record["sk"], {"cod_phone": phone})
            record["cod_phone"] = phone
        return http.respond(200, {"payment": payments.public_view(record)})

    if route == "status":
        gid = _order_id(http.query(event).get("order_id"))
        record = payments.get_payment(shop, payments.KIND_ORDER, gid)
        if not record:
            raise HttpError(404, "Cobro no encontrado", "not_found")
        record = payments.reconcile(shop, record)
        return http.respond(200, {"payment": payments.public_view(record)})

    raise HttpError(404, "Ruta no encontrada", "not_found")
