"""Pedido en grupo: la página propia de cada tienda y la página de cada grupo.

GET  /grupo/{shop}               -> página de la tienda: catálogo de Shopify + "crear pedido en grupo"
GET  /api/grupo/{shop}           -> datos de la tienda y catálogo
POST /api/grupo/{shop}           -> {title, organizer, address} crea el grupo; regresa {id, admin_key}
GET  /g/{gid}                    -> página del grupo (el link que se comparte en WhatsApp)
GET  /api/g/{gid}                -> estado en vivo (la página hace polling); ?catalog=1 agrega el catálogo
POST /api/g/{gid}/unirme         -> {name, phone, lines:[{variant_id, qty}]} se une y le llega el cobro CoDi
POST /api/g/{gid}/cobrar         -> reenvía el cobro (opcional: otro celular)
POST /api/g/{gid}/qr             -> QR CoDi de su parte (si abrió el link en la computadora)
POST /api/g/{gid}/cerrar         -> quien organiza: manda a Shopify UN pedido pagado con lo de quienes pagaron

Llaves: X-Member: "{mid}.{key}" identifica a cada persona; X-Admin: la llave de quien organiza.
"""
import logging
import time

from .. import config, db, directory, group_pages, groups, http
from ..http import HttpError

log = logging.getLogger()

MAX_GROUPS_PER_IP_PER_DAY = 20


def _shop(event) -> str:
    try:
        shop = groups.normalize_shop((event.get("pathParameters") or {}).get("shop", ""))
    except HttpError as exc:
        raise groups.GroupError(404, "Tienda no encontrada", "not_found") from exc
    if not db.get(f"SHOP#{shop}", "META"):
        raise groups.GroupError(404, "Tienda no encontrada", "not_found")
    return shop


def _ip(event) -> str:
    return ((event.get("requestContext") or {}).get("http") or {}).get("sourceIp", "?")


def _me(event, gid: str) -> dict | None:
    mid, _, key = http.headers(event).get("x-member", "").partition(".")
    return groups.member_for(gid, mid, key)


@http.safe
def handler(event, context):
    try:
        return _route(event)
    except groups.GroupError as err:
        if http.path(event).startswith(("/grupo/", "/g/")):
            return http.html(group_pages.group_missing_page(err.message), err.status)
        return http.respond(err.status, {"error": {"code": err.code, "message": err.message}})


def _route(event):
    route = http.path(event)
    method = http.method(event)

    if route.startswith("/grupo/"):
        shop = _shop(event)
        return http.html(group_pages.group_store_page(shop, directory.shop_name(shop)))

    if route.startswith("/api/grupo/"):
        shop = _shop(event)
        if method == "GET":
            return http.respond(200, {"shop_name": directory.shop_name(shop), "products": groups.catalog(shop),
                                      "states": groups.STATES})
        day = time.strftime("%Y%m%d")
        if db.increment(f"RATE#groupnew#{_ip(event)}#{day}", "RATE", 2 * 86400) > MAX_GROUPS_PER_IP_PER_DAY:
            raise groups.GroupError(429, "Creaste demasiados pedidos hoy", "rate_limited")
        gid, admin_key = groups.create(shop, http.json_body(event))
        return http.respond(200, {"id": gid, "admin_key": admin_key,
                                  "url": f"{config.public_base_url()}/g/{gid}"})

    gid = (event.get("pathParameters") or {}).get("gid", "")
    group = groups.load(gid)

    if route.startswith("/g/"):
        return http.html(group_pages.group_page(gid, directory.shop_name(group["shop"]), group["title"]))

    me = _me(event, gid)
    admin = groups.is_admin(group, http.headers(event).get("x-admin", ""))
    action = (event.get("pathParameters") or {}).get("action", "")

    if method == "GET":
        if me:
            me = groups.reconcile(group, me)
        elif admin and group["status"] == groups.OPEN:
            # Quien organiza ve el avance de todos: concilia a quien tenga un cobro vigente.
            now = int(time.time())
            for m in groups.members(gid):
                if groups._active_charge_left(m, now):
                    groups.reconcile(group, m)
        out = groups.view(group, me, admin)
        if http.query(event).get("catalog"):
            out["products"] = groups.catalog(group["shop"])
        return http.respond(200, out)

    body = http.json_body(event)
    if action == "unirme":
        if me:
            raise groups.GroupError(409, "Ya estás en este pedido", "already_member")
        me, key = groups.join(group, body)
        try:
            me = groups.charge(group, me)
        except groups.GroupError as err:
            # Ya quedó registrada: puede pedir el QR o reintentar el cobro.
            out = groups.view(group, me, admin)
            out.update({"member_key": f"{me['mid']}.{key}", "warning": err.message})
            return http.respond(200, out)
        out = groups.view(group, me, admin)
        out["member_key"] = f"{me['mid']}.{key}"
        return http.respond(200, out)

    if action in ("cobrar", "qr"):
        if not me:
            raise groups.GroupError(403, "Primero únete al pedido", "not_member")
        me = groups.charge(group, me, body.get("phone") or "") if action == "cobrar" else groups.qr(group, me)
        return http.respond(200, groups.view(group, me, admin))

    if action == "cerrar":
        if not admin:
            raise groups.GroupError(403, "Solo quien organiza puede cerrar el pedido", "not_admin")
        group = groups.close(group)
        return http.respond(200, groups.view(group, me, admin))

    raise groups.GroupError(404, "Acción desconocida", "not_found")
