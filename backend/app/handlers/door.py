"""Pago al recibir con CoDi: el repartidor escanea la etiqueta del paquete y cobra en la puerta.

GET  /entrega/{token}                   -> pantalla del repartidor (celular)
GET  /entrega/{token}/etiqueta          -> etiqueta imprimible con el QR para pegar en el paquete
GET  /api/entrega/{token}               -> estado del cobro (la pantalla hace polling)
POST /api/entrega/{token}/cobrar        -> {phone?} solicitud de cobro CoDi a la app bancaria del cliente
POST /api/entrega/{token}/qr            -> QR CoDi de 10 minutos en la pantalla del repartidor
POST /api/entrega/{token}/entregado     -> ya pagado: el pedido se marca como entregado en Shopify
POST /api/entrega/{token}/rechazado     -> el cliente no recibió el paquete

El token de la etiqueta es aleatorio (128 bits): solo quien tiene el paquete en la mano lo conoce.
"""
import logging
import time

from .. import config, db, directory, http, payments, pey, shopify, web
from ..http import HttpError

log = logging.getLogger()

MAX_PUSH_PER_ORDER_PER_HOUR = 6
MAX_PUSH_PER_PHONE_PER_HOUR = 4


def _load(event) -> tuple[str, str, dict]:
    token = (event.get("pathParameters") or {}).get("token", "")
    try:
        shop, record = payments.delivery(token)
    except ValueError as exc:
        raise HttpError(404, "Etiqueta no encontrada", "not_found") from exc
    return token, shop, record


def _view(shop: str, record: dict) -> dict:
    return {
        "shop_name": directory.shop_name(shop),
        "name": record.get("name"),
        "amount": record.get("amount"),
        "items": record.get("items") or [],
        "status": record.get("status"),
        "qr_string": record.get("qr_string") if record.get("status") != payments.PAID else None,
        "push_sent_to": record.get("phone_masked"),
        "cod_phone": payments.mask_phone(record.get("cod_phone", "")),
        "seconds_to_pay": record.get("seconds_to_pay"),
        "delivered": bool(record.get("delivered_at")),
        "refused": bool(record.get("refused_at")),
    }


def _charge(shop: str, record: dict, body: dict) -> dict:
    if record.get("status") == payments.PAID:
        return record
    phone = payments.normalize_mx_phone(body.get("phone") or "") or record.get("cod_phone", "")
    if not phone:
        raise HttpError(400, "Escribe el celular de 10 dígitos del cliente", "invalid_phone")
    hour = time.strftime("%Y%m%d%H")
    if db.increment(f"RATE#door#{record['name']}#{shop}#{hour}", "RATE", 7200) > MAX_PUSH_PER_ORDER_PER_HOUR or \
            db.increment(f"RATE#push#{phone}#{hour}", "RATE", 7200) > MAX_PUSH_PER_PHONE_PER_HOUR:
        raise HttpError(429, "Demasiados cobros enviados. Usa el QR o intenta en unos minutos.", "rate_limited")
    payments.door_started(record)
    try:
        return payments.send_push(shop, payments.KIND_ORDER, record["ref_gid"], phone)
    except pey.PeyError as exc:
        raise HttpError(502, f"No se pudo enviar el cobro: {exc.message}", "pey_error") from exc


@http.safe
def handler(event, context):
    route = http.path(event)
    method = http.method(event)

    if route.startswith("/entrega/"):
        try:
            token, shop, record = _load(event)
        except HttpError:
            return http.html("<h1>Etiqueta no encontrada</h1>", 404)
        if route.endswith("/etiqueta"):
            return http.html(web.label_page(f"{config.public_base_url()}/entrega/{token}",
                                            directory.shop_name(shop), record))
        return http.html(web.door_page(token))

    token, shop, record = _load(event)
    action = (event.get("pathParameters") or {}).get("action", "")

    if method == "GET":
        record = payments.reconcile(shop, record) or record
        return http.respond(200, _view(shop, record))

    body = http.json_body(event)
    if action == "cobrar":
        record = _charge(shop, record, body)
    elif action == "qr":
        if record.get("status") != payments.PAID:
            payments.door_started(record)
            try:
                record = payments.door_qr(shop, record)
            except pey.PeyError as exc:
                raise HttpError(502, f"No se pudo generar el QR: {exc.message}", "pey_error") from exc
    elif action == "entregado":
        if record.get("status") != payments.PAID:
            raise HttpError(409, "Aún no está pagado: no entregues el paquete.", "not_paid")
        if not record.get("delivered_at"):
            gid = record.get("order_gid") or record["ref_gid"]
            try:
                shopify.fulfill_order(shop, gid)
            except Exception:  # noqa: BLE001 - p. ej. falta el permiso de preparación de pedidos
                log.exception("No se pudo marcar como preparado %s", record.get("name"))
            try:
                shopify.add_tags(shop, gid, ["entregado-codi"])
            except Exception:  # noqa: BLE001
                log.exception("No se pudo etiquetar %s", record.get("name"))
            now = int(time.time())
            db.update(record["pk"], record["sk"], {"delivered_at": now})
            record["delivered_at"] = now
    elif action == "rechazado":
        if record.get("status") == payments.PAID:
            raise HttpError(409, "El pedido ya está pagado: entrega el paquete.", "already_paid")
        if not record.get("refused_at"):
            try:
                shopify.add_tags(shop, record["ref_gid"], ["rechazado-en-puerta"])
            except Exception:  # noqa: BLE001
                log.exception("No se pudo etiquetar %s", record.get("name"))
            now = int(time.time())
            db.update(record["pk"], record["sk"], {"refused_at": now})
            record["refused_at"] = now
    else:
        raise HttpError(404, "Acción desconocida", "not_found")
    return http.respond(200, _view(shop, record))
