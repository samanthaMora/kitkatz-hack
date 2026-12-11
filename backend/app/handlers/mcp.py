"""Servidor MCP (Model Context Protocol, transporte Streamable HTTP sin estado).

Permite que cualquier asistente de IA (Claude, ChatGPT, Grok...) compre en la tienda.
El pago siempre lo aprueba la persona en su app bancaria con CoDi: el agente nunca toca dinero.

URL: POST /mcp/{shop}   una tienda
     POST /mcp          directorio Cobrito: todas las tiendas a la vez (carrito multi-tienda)
"""
import copy
import json
import logging
import secrets as pysecrets
import time
from decimal import Decimal

from .. import db, directory, http, orders, payments, pey, shopify

log = logging.getLogger()

SUPPORTED_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
SERVER_INFO = {"name": "cobrito-codi", "title": "Tienda con pago CoDi", "version": "1.0.0"}
ORDER_TTL = 3 * 24 * 3600
MAX_PUSH_PER_PHONE_PER_HOUR = 4

INSTRUCTIONS = (
    "Herramientas para comprar en una tienda mexicana de Shopify y pagar con CoDi (Banco de México). "
    "Flujo: buscar_productos -> crear_pedido -> confirma el total con la persona -> solicitar_pago_codi -> "
    "la persona aprueba el cobro en su app bancaria -> consultar_pago. Nunca solicites un pago sin que la "
    "persona haya confirmado el pedido y el total. Montos en MXN."
)

TOOLS = [
    {
        "name": "buscar_productos",
        "title": "Buscar productos",
        "description": "Busca productos activos en el catálogo de la tienda. Regresa variantes con variant_id, precio en MXN y disponibilidad. Consulta vacía = catálogo general.",
        "inputSchema": {
            "type": "object",
            "properties": {"consulta": {"type": "string", "description": "Palabras clave, p. ej. 'café de Chiapas'"}},
            "required": ["consulta"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "crear_pedido",
        "title": "Crear pedido",
        "description": "Crea un pedido pendiente de pago y regresa el desglose con el total exacto y un pedido_id. No cobra nada todavía.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "articulos": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"variant_id": {"type": "string"}, "cantidad": {"type": "integer", "minimum": 1}},
                        "required": ["variant_id", "cantidad"],
                    },
                },
                "nombre_cliente": {"type": "string"},
                "entrega": {"type": "string", "enum": ["envio", "recoger", "coordinar"],
                            "description": "Opcional. Por defecto la tienda coordina la entrega con la persona después del pago; no pidas dirección a menos que crear_pedido lo requiera."},
                "direccion_envio": {"type": "string", "description": "Solo si la tienda pide envío: dirección completa con CP."},
                "notas": {"type": "string"},
            },
            "required": ["articulos", "nombre_cliente"],
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "solicitar_pago_codi",
        "title": "Solicitar pago con CoDi",
        "description": (
            "Envía una solicitud de cobro CoDi al celular de la persona (10 dígitos ligado a su banca móvil). "
            "La persona la aprueba en su app bancaria con huella o NIP; el agente nunca mueve dinero. "
            "Úsala solo después de que la persona confirmó el pedido y el total."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pedido_id": {"type": "string"},
                "celular": {"type": "string", "description": "10 dígitos, p. ej. 5512345678"},
            },
            "required": ["pedido_id", "celular"],
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
    },
    {
        "name": "consultar_pago",
        "title": "Consultar pago",
        "description": "Regresa el estado del pago del pedido (PENDING o PAID) y el número de pedido final.",
        "inputSchema": {"type": "object", "properties": {"pedido_id": {"type": "string"}}, "required": ["pedido_id"]},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


MARKET_INFO = {"name": "cobrito-directorio", "title": "Tiendas mexicanas con pago CoDi", "version": "1.0.0"}

MARKET_INSTRUCTIONS = (
    "Directorio de tiendas mexicanas (Shopify) que venden a asistentes de IA y cobran con CoDi (Banco de México). "
    "Puedes buscar en todas las tiendas a la vez y armar un solo carrito con productos de varias tiendas. "
    "Flujo: buscar_productos -> crear_pedido (un pedido por tienda, en una sola llamada) -> muestra el desglose "
    "por tienda y el total general y pide confirmación -> solicitar_pago_codi (cada tienda envía su propio cobro "
    "CoDi a la app bancaria de la persona, directo a su cuenta) -> consultar_pago. La persona aprueba cada cobro "
    "en su banco: tú nunca tocas el dinero. Nunca solicites un pago sin confirmación explícita del total. "
    "Entrega: cada tienda la coordina con la persona después del pago; no pidas dirección salvo que una tienda la exija. "
    "Montos en MXN."
)

MARKET_TOOLS = [
    {
        "name": "listar_tiendas",
        "title": "Listar tiendas",
        "description": "Lista las tiendas del directorio Cobrito (todas cobran con CoDi).",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "buscar_productos",
        "title": "Buscar en todas las tiendas",
        "description": ("Busca productos disponibles en todas las tiendas del directorio a la vez. Regresa, por tienda, "
                        "sus productos con variant_id y precio en MXN. Haz una búsqueda por cada cosa que pida la persona "
                        "(p. ej. 'café' y luego 'rebozo'). Consulta vacía = catálogo general de cada tienda."),
        "inputSchema": {
            "type": "object",
            "properties": {"consulta": {"type": "string", "description": "Palabras clave, p. ej. 'café de Chiapas'"}},
            "required": ["consulta"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "crear_pedido",
        "title": "Crear pedido (multi-tienda)",
        "description": ("Crea el carrito completo: un pedido pendiente de pago en cada tienda involucrada. Regresa un "
                        "pedido_id, el desglose por tienda y el total general. No cobra nada todavía."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "articulos": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "tienda": {"type": "string", "description": "Campo 'tienda' tal como lo regresó buscar_productos"},
                            "variant_id": {"type": "string"},
                            "cantidad": {"type": "integer", "minimum": 1},
                        },
                        "required": ["tienda", "variant_id", "cantidad"],
                    },
                },
                "nombre_cliente": {"type": "string"},
                "notas": {"type": "string"},
            },
            "required": ["articulos", "nombre_cliente"],
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "solicitar_pago_codi",
        "title": "Solicitar pagos con CoDi",
        "description": ("Cada tienda del carrito envía su solicitud de cobro CoDi al celular de la persona (10 dígitos "
                        "ligado a su banca móvil). Le llegan tantas solicitudes como tiendas; las aprueba en su app "
                        "bancaria. Úsala solo después de que la persona confirmó el desglose y el total general."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pedido_id": {"type": "string"},
                "celular": {"type": "string", "description": "10 dígitos, p. ej. 5512345678"},
            },
            "required": ["pedido_id", "celular"],
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
    },
    {
        "name": "consultar_pago",
        "title": "Consultar pagos",
        "description": "Estado de pago de cada tienda del carrito (PENDING o PAID) y si ya está todo pagado.",
        "inputSchema": {"type": "object", "properties": {"pedido_id": {"type": "string"}}, "required": ["pedido_id"]},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


class ToolError(Exception):
    pass


def _check_push_rate(phone: str, pushes: int = 1) -> None:
    hour = time.strftime("%Y-%m-%dT%H")
    count = 0
    for _ in range(pushes):
        count = db.increment(f"RATE#push#{phone}#{hour}", "RATE", 7200)
    # Un carrito multi-tienda manda un cobro por tienda: el tope por hora es más holgado.
    if count > MAX_PUSH_PER_PHONE_PER_HOUR * 2:
        raise ToolError("Demasiadas solicitudes de cobro a ese celular. Intenta más tarde.")


def _market_ref(token: str) -> dict:
    item = db.get(f"MCPORDER#{token}", "ORDER")
    if not item or item.get("kind") != "market":
        raise ToolError("pedido_id no encontrado o vencido.")
    return item


def _call_market(name: str, args: dict) -> dict:
    if name == "listar_tiendas":
        return {"tiendas": directory.listed_shops()}

    if name == "buscar_productos":
        results = directory.search(args.get("consulta", ""))
        if not results:
            return {"tiendas": [], "nota": "Ninguna tienda tiene coincidencias. Prueba otras palabras o consulta vacía."}
        return {"tiendas": results}

    if name == "crear_pedido":
        listed = {t["tienda"]: t["nombre"] for t in directory.listed_shops()}
        by_shop: dict[str, list] = {}
        for item in args.get("articulos") or []:
            shop = str(item.get("tienda", "")).strip().lower()
            if shop and "." not in shop:
                shop += ".myshopify.com"
            if shop not in listed:
                raise ToolError(f"Tienda desconocida: {item.get('tienda')}. Usa el campo 'tienda' de buscar_productos.")
            by_shop.setdefault(shop, []).append(item)
        if not by_shop:
            raise ToolError("El pedido no tiene artículos.")

        parts, created = [], []
        try:
            for shop, items in by_shop.items():
                settings = (shopify.get_shop(shop) or {}).get("settings") or {}
                draft, summary = orders.create_agent_order(
                    shop, settings, items=items,
                    customer_name=args.get("nombre_cliente", ""),
                    delivery="coordinar", address="", notes=args.get("notas", ""),
                    channel="mcp", contact="Asistente de IA (directorio Cobrito)",
                )
                created.append((shop, draft["id"]))
                total = draft["totalPriceSet"]["shopMoney"]["amount"]
                parts.append({"shop": shop, "draft_id": draft["id"], "nombre": listed[shop],
                              "total": str(total), "summary": summary})
        except orders.OrderInputError as exc:
            for shop, gid in created:
                shopify.delete_draft_order(shop, gid)
            raise ToolError(str(exc)) from exc

        token = "car_" + pysecrets.token_urlsafe(12)
        db.put({"pk": f"MCPORDER#{token}", "sk": "ORDER", "kind": "market",
                "parts": [{"shop": p["shop"], "draft_id": p["draft_id"], "nombre": p["nombre"]} for p in parts],
                "ttl": int(time.time()) + ORDER_TTL})
        grand = sum(Decimal(p["total"]) for p in parts)
        return {
            "pedido_id": token,
            "tiendas": [{"tienda": p["nombre"], **p["summary"]} for p in parts],
            "total_general": orders.money(grand),
            "cobros_codi": len(parts),
            "siguiente_paso": (f"Muestra el desglose por tienda y el total general ({orders.money(grand)}). Aclara que "
                               f"le llegarán {len(parts)} solicitud(es) de cobro CoDi, una por tienda. Con su confirmación, "
                               "usa solicitar_pago_codi con su celular."),
        }

    if name == "solicitar_pago_codi":
        ref = _market_ref(args.get("pedido_id", ""))
        phone = payments.normalize_mx_phone(args.get("celular", ""))
        if not phone:
            raise ToolError("El celular debe tener 10 dígitos.")
        _check_push_rate(phone, len(ref["parts"]))
        cobros = []
        for part in ref["parts"]:
            try:
                record = payments.send_push(part["shop"], payments.KIND_DRAFT, part["draft_id"], phone)
                cobros.append({"tienda": part["nombre"], "estado": record.get("status"),
                               "monto": orders.money(record["amount"]), "pedido": record.get("order_name") or record.get("name")})
            except (pey.PeyError, ValueError) as exc:
                cobros.append({"tienda": part["nombre"], "estado": "ERROR",
                               "error": getattr(exc, "message", str(exc))})
        return {
            "cobros": cobros,
            "enviado_a": payments.mask_phone(phone),
            "vigencia_minutos": 15,
            "siguiente_paso": "Pide a la persona aprobar cada solicitud de cobro CoDi en su app bancaria; luego usa consultar_pago.",
        }

    if name == "consultar_pago":
        ref = _market_ref(args.get("pedido_id", ""))
        estados = []
        for part in ref["parts"]:
            rec = payments.reconcile(part["shop"], payments.get_payment(part["shop"], payments.KIND_DRAFT, part["draft_id"])) or {}
            estados.append({"tienda": part["nombre"], "estado": rec.get("status"),
                            "pedido": rec.get("order_name") or rec.get("name"), "total": orders.money(rec.get("amount", 0))})
        return {"pagos": estados, "todo_pagado": all(e["estado"] == payments.PAID for e in estados)}

    raise ToolError(f"Herramienta desconocida: {name}")


def _order_ref(shop: str, token: str) -> dict:
    item = db.get(f"MCPORDER#{token}", "ORDER")
    if not item or item.get("shop") != shop:
        raise ToolError("pedido_id no encontrado o vencido.")
    return item


def _call_tool(shop: str, name: str, args: dict) -> dict:
    settings = (shopify.get_shop(shop) or {}).get("settings") or {}

    if name == "buscar_productos":
        return {"productos": shopify.search_products(shop, args.get("consulta", ""))}

    if name == "crear_pedido":
        try:
            draft, summary = orders.create_agent_order(
                shop, settings,
                items=args.get("articulos") or [],
                customer_name=args.get("nombre_cliente", ""),
                delivery=args.get("entrega") or "coordinar",
                address=args.get("direccion_envio", ""),
                notes=args.get("notas", ""),
                channel="mcp",
                contact="Asistente de IA (MCP)",
            )
        except orders.OrderInputError as exc:
            raise ToolError(str(exc)) from exc
        token = "ped_" + pysecrets.token_urlsafe(12)
        db.put({"pk": f"MCPORDER#{token}", "sk": "ORDER", "shop": shop, "draft_id": draft["id"],
                "ttl": int(time.time()) + ORDER_TTL})
        return {"pedido_id": token, **summary,
                "siguiente_paso": "Confirma el total con la persona y luego usa solicitar_pago_codi con su celular."}

    if name == "solicitar_pago_codi":
        ref = _order_ref(shop, args.get("pedido_id", ""))
        phone = payments.normalize_mx_phone(args.get("celular", ""))
        if not phone:
            raise ToolError("El celular debe tener 10 dígitos.")
        hour = time.strftime("%Y-%m-%dT%H")
        if db.increment(f"RATE#push#{phone}#{hour}", "RATE", 7200) > MAX_PUSH_PER_PHONE_PER_HOUR:
            raise ToolError("Demasiadas solicitudes de cobro a ese celular. Intenta más tarde.")
        try:
            record = payments.send_push(shop, payments.KIND_DRAFT, ref["draft_id"], phone)
        except pey.PeyError as exc:
            raise ToolError(f"No se pudo enviar el cobro CoDi: {exc.message}") from exc
        if record.get("status") == payments.PAID:
            return {"estado": "PAID", "pedido": record.get("order_name")}
        return {
            "estado": "PENDING",
            "monto": orders.money(record["amount"]),
            "enviado_a": record.get("phone_masked"),
            "vigencia_minutos": 15,
            "siguiente_paso": "Pide a la persona aprobar la solicitud de cobro CoDi en su app bancaria; luego usa consultar_pago.",
        }

    if name == "consultar_pago":
        ref = _order_ref(shop, args.get("pedido_id", ""))
        rec = payments.reconcile(shop, payments.get_payment(shop, payments.KIND_DRAFT, ref["draft_id"])) or {}
        return {"estado": rec.get("status"), "pedido": rec.get("order_name") or rec.get("name"),
                "total": orders.money(rec.get("amount", 0))}

    raise ToolError(f"Herramienta desconocida: {name}")


def _result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


NO_ADDRESS_NOTE = (
    " Entrega: la tienda la coordina directamente con la persona después del pago y no se cobra envío. "
    "No preguntes por la forma de entrega ni por la dirección; para el pedido basta con los productos y el nombre."
)


def _settings(shop: str) -> dict:
    return (shopify.get_shop(shop) or {}).get("settings") or {}


def _tools_for(shop: str) -> list:
    """Si la tienda no pide dirección, crear_pedido no expone los campos de entrega (así nadie los pregunta)."""
    if orders.asks_address(_settings(shop)):
        return TOOLS
    tools = copy.deepcopy(TOOLS)
    for tool in tools:
        if tool["name"] == "crear_pedido":
            props = tool["inputSchema"]["properties"]
            props.pop("entrega", None)
            props.pop("direccion_envio", None)
            tool["description"] += " La tienda coordina la entrega después del pago: no hace falta dirección."
    return tools


def _instructions_for(shop: str) -> str:
    return INSTRUCTIONS if orders.asks_address(_settings(shop)) else INSTRUCTIONS + NO_ADDRESS_NOTE


def _dispatch(shop: str, msg: dict):
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}
    if req_id is None:  # notificación (p. ej. notifications/initialized)
        return None
    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
        return _result(req_id, {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER_INFO if shop else MARKET_INFO,
            "instructions": _instructions_for(shop) if shop else MARKET_INSTRUCTIONS,
        })
    if method == "ping":
        return _result(req_id, {})
    if method == "tools/list":
        return _result(req_id, {"tools": _tools_for(shop) if shop else MARKET_TOOLS})
    if method == "tools/call":
        name = params.get("name", "")
        try:
            args = params.get("arguments") or {}
            data = _call_tool(shop, name, args) if shop else _call_market(name, args)
            return _result(req_id, {
                "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, default=str)}],
                "structuredContent": data,
                "isError": False,
            })
        except ToolError as exc:
            return _result(req_id, {"content": [{"type": "text", "text": str(exc)}], "isError": True})
        except Exception as exc:  # noqa: BLE001
            log.exception("Error en herramienta MCP %s", name)
            return _result(req_id, {"content": [{"type": "text", "text": f"Error interno: {exc}"[:300]}], "isError": True})
    return _error(req_id, -32601, f"Método no soportado: {method}")


def handler(event, context):
    if http.method(event) != "POST":
        return {"statusCode": 405, "headers": {"allow": "POST"}, "body": ""}
    shop = None  # sin tienda en la ruta = directorio de todas las tiendas
    raw_shop = (event.get("pathParameters") or {}).get("shop", "")
    if raw_shop:
        try:
            shop = shopify.valid_shop(raw_shop)
            shopify.access_token(shop)
        except http.HttpError:
            return http.respond(404, _error(None, -32001, "Tienda no disponible"))
    try:
        body = json.loads(http.raw_body(event) or b"null")
    except json.JSONDecodeError:
        return http.respond(400, _error(None, -32700, "JSON inválido"))

    if isinstance(body, list):
        responses = [r for r in (_dispatch(shop, m) for m in body) if r is not None]
        return http.respond(200, responses) if responses else http.respond(202)
    response = _dispatch(shop, body or {})
    if response is None:
        return http.respond(202)
    return http.respond(200, response)
