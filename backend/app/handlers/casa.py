"""La lista del súper de la casa: página de la tienda, app de la casa y su API.

GET  /  y  /super              -> portada con el directorio de tiendas registradas
GET  /t/{tienda}               -> link corto de la tienda (nombre corto o dominio de Shopify); /super/{tienda} sigue vivo
GET  /api/super                -> lista de tiendas con una muestra de su catálogo
GET  /super/{shop}             -> página de la tienda: "haz el súper de tu casa platicando"
POST /api/super/{shop}         -> {name, person, phone, address} crea la casa; regresa {id, key}
GET  /c/{cid}                  -> la app de la casa (chat con el asistente + lista compartida)
GET  /api/c/{cid}?after=ts     -> estado: personas, lista, mensajes nuevos, pago en curso (la app hace polling)
POST /api/c/{cid}/entrar       -> {name, phone} unirse a la casa
POST /api/c/{cid}/mensaje      -> {text, image?} mensaje al chat; el asistente contesta de forma asíncrona
POST /api/c/{cid}/lista        -> {variant_id, delta} agregar o quitar a mano
POST /api/c/{cid}/tienda       -> {shop} cambia la tienda activa (cada tienda guarda su lista)
POST /api/c/{cid}/siempre      -> agrega lo del último pedido
POST /api/c/{cid}/celular      -> {phone} registra el celular para los cobros
POST /api/c/{cid}/pagar        -> {mode: uno|parejo|cada_quien} arma el pedido y manda los cobros CoDi
POST /api/c/{cid}/cobrar       -> {pid?} reenvía mi cobro, o manda a mi celular la parte de alguien más
POST /api/c/{cid}/qr           -> QR CoDi de mi parte
POST /api/c/{cid}/cerrar       -> en "cada quien lo suyo": manda el pedido con lo ya pagado
POST /api/c/{cid}/cancelar     -> cancela el pedido si nadie ha pagado

Llave: X-Member: "{pid}.{key}" identifica a cada persona de la casa.
"""
import base64
import binascii
import json
import logging
import os
import time

import boto3

from .. import casa, casa_pages, config, db, directory, groups, http
from ..http import HttpError

log = logging.getLogger()

MAX_HOUSES_PER_IP_PER_DAY = 15
MAX_HOUSES_GLOBAL_PER_DAY = 400
MAX_MESSAGES_PER_HOUSE_PER_DAY = 300
MAX_IMAGES_PER_HOUSE_PER_DAY = 30
MAX_MESSAGES_GLOBAL_PER_DAY = 3000
MAX_IMAGE_BYTES = 330_000
MAGIC = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png", b"RIFF": "image/webp"}

_lambda = None


def _invoke_worker(payload: dict) -> None:
    global _lambda
    if _lambda is None:
        _lambda = boto3.client("lambda")
    _lambda.invoke(FunctionName=os.environ["CASA_WORKER_FN"], InvocationType="Event",
                   Payload=json.dumps(payload).encode())


def _shop(event) -> str:
    try:
        shop = groups.normalize_shop(directory.resolve((event.get("pathParameters") or {}).get("shop", "")))
    except HttpError as exc:
        raise casa.CasaError(404, "Tienda no encontrada", "not_found") from exc
    if not db.get(f"SHOP#{shop}", "META"):
        raise casa.CasaError(404, "Tienda no encontrada", "not_found")
    return shop


def _sample(products: list[dict], n: int = 4) -> list[dict]:
    """Una probadita del catálogo: un producto con foto de cada pasillo, no los primeros del abecedario."""
    seen, out = set(), []
    for p in products:
        if p.get("image") and p.get("type") not in seen:
            seen.add(p.get("type"))
            out.append(p)
    return (out + [p for p in products if p not in out])[:n]


def _ip(event) -> str:
    # Detrás del dominio corto (Netlify) la IP de origen es la del proxy; la de la persona viene en este encabezado.
    # Se puede falsificar llamando directo a la API, por eso además hay un tope global de casas por día.
    forwarded = http.headers(event).get("x-nf-client-connection-ip", "").strip()[:45]
    return forwarded or ((event.get("requestContext") or {}).get("http") or {}).get("sourceIp", "?")


def _store_image(cid: str, b64: str) -> str:
    try:
        raw = base64.b64decode(b64 or "", validate=True)
    except (binascii.Error, ValueError) as exc:
        raise casa.CasaError(400, "La foto no se pudo leer", "bad_image") from exc
    media = next((m for magic, m in MAGIC.items() if raw.startswith(magic)), None)
    if not media or len(raw) > MAX_IMAGE_BYTES:
        raise casa.CasaError(400, "La foto es muy pesada o no es una imagen", "bad_image")
    sk = f"IMG#{time.time_ns() // 1000}"
    db.table().put_item(Item={"pk": casa._pk(cid), "sk": sk, "data": raw, "media_type": media,
                              "ttl": int(time.time()) + 86400})
    return sk


@http.safe
def handler(event, context):
    try:
        return _route(event)
    except groups.GroupError as err:
        if http.path(event).startswith(("/super/", "/t/", "/c/")):
            return http.html(casa_pages.missing_page(err.message), err.status)
        return http.respond(err.status, {"error": {"code": err.code, "message": err.message}})


def _route(event):
    route = http.path(event)
    method = http.method(event)

    if route in ("/super", "/super/"):
        return http.html(casa_pages.directory_page())

    if route in ("/api/super", "/api/super/"):
        out = []
        for e in casa.stores():
            try:
                products = groups.catalog(e["shop"])
            except Exception:  # noqa: BLE001 - una tienda caída no tumba el directorio
                log.exception("No se pudo leer el catálogo de %s", e["shop"])
                products = []
            out.append({"id": e["id"], "name": e["name"], "description": e["description"], "count": len(products),
                        "kind": e.get("kind") or "super",
                        "sample": [{"title": p["title"], "image": p["image"]} for p in _sample(products)]})
        return http.respond(200, {"stores": out, "states": groups.STATES})

    if route.startswith(("/super/", "/t/")):
        shop = _shop(event)
        return http.html(casa_pages.store_page(shop, directory.shop_name(shop), directory.kind(shop)))

    if route.startswith("/api/super/"):
        shop = _shop(event)
        if method == "GET":
            return http.respond(200, {"shop_name": directory.shop_name(shop), "products": groups.catalog(shop),
                                      "states": groups.STATES})
        day = time.strftime("%Y%m%d")
        if db.increment(f"RATE#casanew#{_ip(event)}#{day}", "RATE", 2 * 86400) > MAX_HOUSES_PER_IP_PER_DAY:
            raise casa.CasaError(429, "Creaste demasiadas casas hoy", "rate_limited")
        if db.increment(f"RATE#casanew#all#{day}", "RATE", 2 * 86400) > MAX_HOUSES_GLOBAL_PER_DAY:
            raise casa.CasaError(429, "Hoy se crearon demasiadas casas, intenta mañana", "rate_limited")
        cid, key = casa.create(shop, http.json_body(event))
        return http.respond(200, {"id": cid, "key": key, "url": f"{config.share_base_url()}/c/{cid}"})

    cid = (event.get("pathParameters") or {}).get("cid", "")
    house = casa.load(cid)

    if route.startswith("/c/"):
        return http.html(casa_pages.app_page(cid, house["name"], directory.shop_name(house["shop"])))

    pid, _, key = http.headers(event).get("x-member", "").partition(".")
    me = casa.person_for(cid, pid, key)
    action = (event.get("pathParameters") or {}).get("action", "")

    def state(after: int = 0, **extra):
        fresh = db.get(house["pk"], "META") or house
        out = casa.state(fresh, me, after)
        out.update(extra)
        return http.respond(200, out)

    if method == "GET":
        q = http.query(event)
        try:
            after = max(0, int(q.get("after") or 0))
        except ValueError:
            after = 0
        out = casa.state(house, me, after)
        if q.get("catalog") and me:
            out["products"] = groups.catalog(house["shop"])
        return http.respond(200, out)

    body = http.json_body(event)
    if action == "entrar":
        if me:
            return state()
        me, member_key = casa.join(house, body.get("name"), body.get("phone"))
        return state(key=member_key, products=groups.catalog(house["shop"]))

    if not me:
        raise casa.CasaError(403, "Primero únete a la casa", "not_member")
    after = int(body.get("after") or 0) if str(body.get("after") or "0").isdigit() else 0

    if action == "mensaje":
        text = groups._clean(body.get("text"), 800)
        image = body.get("image") or ""
        if not text and not image:
            raise casa.CasaError(400, "Escribe un mensaje", "empty")
        day = time.strftime("%Y%m%d")
        if db.increment(f"RATE#casamsg#{cid}#{day}", "RATE", 2 * 86400) > MAX_MESSAGES_PER_HOUSE_PER_DAY or \
                db.increment(f"RATE#casamsg#all#{day}", "RATE", 2 * 86400) > MAX_MESSAGES_GLOBAL_PER_DAY:
            raise casa.CasaError(429, "Por hoy ya fueron muchos mensajes. Pueden seguir agregando a mano en la Lista.",
                                 "rate_limited")
        image_sk = ""
        if image:
            if db.increment(f"RATE#casaimg#{cid}#{day}", "RATE", 2 * 86400) > MAX_IMAGES_PER_HOUSE_PER_DAY:
                raise casa.CasaError(429, "Por hoy ya fueron muchas fotos", "rate_limited")
            image_sk = _store_image(cid, image)
        casa.post(cid, "user", text, me, image=image_sk)
        db.update(house["pk"], "META", {"typing_until": int(time.time()) + 60})
        _invoke_worker({"casa": cid, "pid": me["pid"]})
        return state(after)

    if action == "lista":
        try:
            delta = int(body.get("delta") or 0)
        except (TypeError, ValueError):
            delta = 0
        if delta > 0:
            casa.add_item(house, me, body.get("variant_id"), min(delta, casa.MAX_QTY))
        elif delta < 0:
            casa.remove_item(house, me, body.get("variant_id"), -delta)
        return state(after)

    if action == "tienda":
        casa.switch_shop(house, me, body.get("shop"))
        fresh = db.get(house["pk"], "META") or house
        return state(after, products=groups.catalog(fresh["shop"]))

    if action == "siempre":
        casa._require_no_round(house)
        if not casa.add_usual(house, me):
            raise casa.CasaError(409, "Todavía no hay un pedido anterior", "no_usual")
        return state(after)

    if action == "celular":
        me = casa.set_phone(me, body.get("phone"))
        return state(after)

    if action == "pagar":
        if body.get("phone"):
            me = casa.set_phone(me, body.get("phone"))
        casa.checkout(house, me, str(body.get("mode") or ""))
        return state(after)

    if action == "cobrar":
        casa.cover(house, me, str(body.get("pid") or me["pid"]))
        return state(after)

    if action == "qr":
        group = casa.current_round(house)
        member = group and db.get(group["pk"], f"M#{me['pid']}")
        if not member:
            raise casa.CasaError(409, "No tienes una parte por pagar", "no_share")
        groups.qr(group, member)
        return state(after)

    if action == "cerrar":
        casa.close_partial(house)
        return state(after)

    if action == "cancelar":
        casa.cancel_round(house, me)
        return state(after)

    raise casa.CasaError(404, "Acción desconocida", "not_found")
