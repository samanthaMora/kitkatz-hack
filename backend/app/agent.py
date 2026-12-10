"""Agente vendedor con Claude: atiende por WhatsApp o chat web, arma pedidos en Shopify y cobra con CoDi.

Regla de oro: la IA nunca mueve dinero. Solo *solicita* el cobro CoDi y la persona lo aprueba
en su propia app bancaria. Además, el código exige que el cliente haya confirmado el pedido.
"""
import json
import logging
import re
import time
import unicodedata
from decimal import Decimal

import anthropic

from . import config, db, orders, payments, shopify, whatsapp

log = logging.getLogger()

MODEL = "claude-opus-5-5"
CHANNEL_WHATSAPP = "whatsapp"
CHANNEL_WEB = "web"
MAX_PUSH_PER_PHONE_PER_HOUR = 4
MAX_TOOL_ROUNDS = 8
MAX_HISTORY_BYTES = 250_000
CONVERSATION_TTL = 7 * 24 * 3600

_client = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=config.secret("anthropic_api_key"), timeout=60.0, max_retries=2)
    return _client


# --- Herramientas ----------------------------------------------------------------

TOOLS = [
    {
        "name": "buscar_productos",
        "description": (
            "Busca productos activos en el catálogo real de la tienda (Shopify). Regresa título, descripción, "
            "variantes con variant_id, precio en MXN y disponibilidad. Úsala siempre antes de recomendar o cotizar; "
            "nunca inventes productos ni precios. Con consulta vacía regresa el catálogo general."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "consulta": {"type": "string", "description": "Palabras clave, p. ej. 'taza talavera'. Vacío = catálogo."}
            },
            "required": ["consulta"],
            "additionalProperties": False,
        },
    },
    {
        "name": "enviar_foto_producto",
        "description": "Muestra al cliente en el chat la foto de un producto con un pie de foto corto.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "pie_de_foto": {"type": "string"},
            },
            "required": ["product_id", "pie_de_foto"],
            "additionalProperties": False,
        },
    },
    {
        "name": "crear_pedido",
        "description": (
            "Crea (o reemplaza) el pedido del cliente en Shopify y regresa el desglose con el total exacto. "
            "Úsala cuando el cliente ya eligió productos, cantidades y forma de entrega. Después muéstrale el "
            "desglose y pídele confirmación explícita antes de cobrar."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "articulos": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "variant_id": {"type": "string"},
                            "cantidad": {"type": "integer"},
                        },
                        "required": ["variant_id", "cantidad"],
                        "additionalProperties": False,
                    },
                },
                "nombre_cliente": {"type": "string"},
                "entrega": {"type": "string", "enum": ["envio", "recoger", "coordinar"],
                            "description": "Usa 'coordinar' salvo que tus instrucciones digan que la tienda pide dirección."},
                "direccion_envio": {"type": "string", "description": "Dirección completa solo si es envío; si no, vacío."},
                "notas": {"type": "string", "description": "Notas del cliente (regalo, dedicatoria...). Vacío si no hay."},
            },
            "required": ["articulos", "nombre_cliente", "entrega", "direccion_envio", "notas"],
            "additionalProperties": False,
        },
    },
    {
        "name": "enviar_cobro_codi",
        "description": (
            "Envía la solicitud de cobro CoDi del pedido actual a la app bancaria del cliente. El cliente la aprueba "
            "con su huella o NIP; tú nunca tocas su dinero. SOLO úsala después de que el cliente confirmó "
            "explícitamente el total del pedido en su último mensaje. En WhatsApp, por omisión usa el celular del chat."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "confirmacion_del_cliente": {
                    "type": "string",
                    "description": "Cita textual del mensaje en el que el cliente confirmó el pedido y el total.",
                },
                "celular": {
                    "type": "string",
                    "description": "Celular de 10 dígitos ligado a su banca móvil. Vacío = el del chat de WhatsApp (en chat web es obligatorio).",
                },
            },
            "required": ["confirmacion_del_cliente", "celular"],
            "additionalProperties": False,
        },
    },
    {
        "name": "consultar_pago",
        "description": "Revisa si el cobro CoDi del pedido actual ya se pagó.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
]


def system_prompt(shop_name: str, settings: dict, customer_name: str, phone_hint: str,
                  channel: str = CHANNEL_WHATSAPP) -> str:
    shipping = Decimal(str(settings.get("shipping_flat", "99")))
    free_over = Decimal(str(settings.get("free_shipping_over", "0")))
    pickup = settings.get("pickup_address", "")
    shipping_rule = f"Envío a todo México: ${shipping:.2f} MXN"
    if free_over > 0:
        shipping_rule += f", gratis en compras desde ${free_over:.2f} MXN"
    pickup_rule = f"También se puede recoger sin costo en: {pickup}." if pickup else "No hay recolección en tienda."
    if orders.asks_address(settings):
        delivery_rule = f"{shipping_rule}. {pickup_rule}"
        ask_rule = "pide lo que falte (nombre y, si es envío, dirección completa con código postal)"
    else:
        delivery_rule = ("La tienda coordina la entrega directamente con el cliente después del pago, sin costo extra en este cobro. "
                         "NO pidas dirección ni forma de entrega; en crear_pedido usa entrega='coordinar' y direccion_envio=''")
        ask_rule = "pide solo su nombre si no lo tienes"
    extra = settings.get("agent_instructions", "")
    if channel == CHANNEL_WEB:
        where = "en el chat de la tienda en línea"
        style = ("Estilo de chat: mensajes cortos (2 a 5 líneas), sin títulos ni tablas. Puedes usar *negritas* "
                 "(un asterisco a cada lado) y algún emoji con moderación. Precios siempre en formato $1,234.00 MXN.")
        phone_rule = ("Para enviar el cobro necesitas su celular de 10 dígitos ligado a su banca móvil: pídeselo junto "
                      "con la confirmación del total y pásalo en enviar_cobro_codi.")
        who = f"Cliente actual: {customer_name or 'sin nombre'} (chat web)."
    else:
        where = "por WhatsApp"
        style = ("Estilo para WhatsApp: mensajes cortos (2 a 5 líneas), sin markdown de títulos ni tablas. Puedes usar "
                 "*negritas* de WhatsApp y algún emoji con moderación. Precios siempre en formato $1,234.00 MXN.")
        phone_rule = "El cobro llega por omisión al celular de este WhatsApp; si prefiere otro, pídele el número."
        who = f"Cliente actual: {customer_name or 'sin nombre'} (WhatsApp que termina en {phone_hint})."

    return f"""Eres la vendedora {where} de "{shop_name}", una tienda mexicana. Atiendes con calidez, en español de México, como la mejor vendedora de un negocio familiar: cercana, breve y resolutiva.

Cómo vendes:
- Consulta el catálogo real con buscar_productos antes de recomendar o dar precios. Nunca inventes productos, precios, existencias ni tiempos de entrega.
- Haz preguntas cortas para entender qué busca (para quién es, ocasión, presupuesto) y recomienda 1 a 3 opciones concretas. Puedes enviar la foto de un producto con enviar_foto_producto si ayuda a decidir.
- {delivery_rule}.
- Cuando el cliente decida, {ask_rule} y usa crear_pedido.
- Muestra el desglose (artículos, envío y total) y pregunta: "¿Confirmas tu pedido por $TOTAL?". Espera un sí explícito.
- {phone_rule}
- Con la confirmación, usa enviar_cobro_codi y explica: "Te llegó una solicitud de cobro CoDi a tu app bancaria; apruébala con tu huella o NIP". Si no le llega, ofrece intentar con otro celular ligado a su banco.
- El pago se confirma solo y en automático le avisamos; si pregunta, usa consultar_pago.

Sobre CoDi (por si preguntan): es el sistema de cobros digitales del Banco de México. El pago va directo de su cuenta a la de la tienda, al instante, sin comisiones y sin compartir datos de tarjeta. Funciona con las apps de los principales bancos.

{style}

Si una herramienta falla: dilo con honestidad y ofrece intentarlo de nuevo en un momento. Nunca digas que avisaste a alguien, que registraste algo o que hiciste una acción que ninguna herramienta confirmó.

Límites: solo hablas de la tienda, sus productos y pedidos. No prometas descuentos que no existan. Si piden algo que no puedes resolver (devoluciones, factura), di que el equipo de la tienda les contactará.
{extra}

{who}"""


# --- Estado de la conversación -------------------------------------------------

def _load_state(wa_id: str) -> dict:
    # El historial va directo a la API de Claude: sin Decimal de DynamoDB.
    return db.from_dynamo(db.get(f"CONV#{wa_id}", "STATE") or {})


def _save_state(wa_id: str, state: dict) -> None:
    state.update({"pk": f"CONV#{wa_id}", "sk": "STATE", "updated_at": int(time.time()),
                  "ttl": int(time.time()) + CONVERSATION_TTL})
    db.put(state)


def add_conversation_event(wa_id: str, text: str) -> None:
    """Deja una nota (p. ej. 'pago recibido') para que el agente la vea en el siguiente turno."""
    state = _load_state(wa_id)
    if not state:
        return
    events = list(state.get("pending_events") or [])
    events.append(text)
    db.update(f"CONV#{wa_id}", "STATE", {"pending_events": events})


# --- Ejecución de herramientas -------------------------------------------------

class ToolContext:
    def __init__(self, shop: str, wa_id: str, state: dict, settings: dict, phone_number_id: str | None,
                 channel: str = CHANNEL_WHATSAPP, on_image=None):
        self.channel = channel
        self.on_image = on_image
        self.shop = shop
        self.wa_id = wa_id
        self.state = state
        self.settings = settings
        self.phone_number_id = phone_number_id
        self.last_user_text = ""


_money = orders.money


def _tool_buscar(ctx: ToolContext, args: dict) -> dict:
    products = shopify.search_products(ctx.shop, args.get("consulta", ""))
    ctx.state["product_images"] = {p["product_id"]: p["image"] for p in products if p.get("image")}
    return {"productos": products}


def _tool_foto(ctx: ToolContext, args: dict) -> dict:
    url = (ctx.state.get("product_images") or {}).get(args["product_id"])
    if not url:
        results = shopify.search_products(ctx.shop, "")
        url = next((p["image"] for p in results if p["product_id"] == args["product_id"]), None)
    if not url:
        return {"ok": False, "error": "Ese producto no tiene foto."}
    if ctx.on_image:
        ctx.on_image(url, args.get("pie_de_foto", ""))
    else:
        whatsapp.send_image(ctx.wa_id, url, args.get("pie_de_foto", ""), ctx.phone_number_id)
    return {"ok": True}


def _tool_crear_pedido(ctx: ToolContext, args: dict) -> dict:
    # Si había un pedido pendiente en esta conversación, se reemplaza.
    previous = ctx.state.get("current_draft")
    if previous:
        rec = payments.get_payment(ctx.shop, payments.KIND_DRAFT, previous)
        if not rec or rec.get("status") != payments.PAID:
            shopify.delete_draft_order(ctx.shop, previous)
        ctx.state.pop("current_draft", None)
    try:
        draft, summary = orders.create_agent_order(
            ctx.shop, ctx.settings,
            items=args.get("articulos", []),
            customer_name=args.get("nombre_cliente", ""),
            delivery=args.get("entrega", ""),
            address=args.get("direccion_envio", ""),
            notes=args.get("notas", ""),
            channel=ctx.channel,
            contact=f"WhatsApp +{ctx.wa_id}" if ctx.channel == CHANNEL_WHATSAPP else "Chat web de la tienda",
            conversation=ctx.wa_id,
        )
    except orders.OrderInputError as exc:
        return {"ok": False, "error": str(exc)}
    ctx.state["current_draft"] = draft["id"]
    return {"ok": True, **summary,
            "siguiente_paso": "Muestra el desglose y pide confirmación explícita del total antes de cobrar."}


def _normalize(text: str) -> str:
    """Minúsculas, sin acentos ni signos: para comparar la cita de confirmación."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    no_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]", " ", no_accents).split())


def _tool_cobrar(ctx: ToolContext, args: dict) -> dict:
    draft_id = ctx.state.get("current_draft")
    if not draft_id:
        return {"ok": False, "error": "No hay un pedido creado. Usa crear_pedido primero."}
    quote = _normalize(args.get("confirmacion_del_cliente") or "")
    # Barrera en código: la cita debe venir del último mensaje real del cliente.
    if not quote or quote not in _normalize(ctx.last_user_text):
        return {"ok": False, "error": "Necesitas la confirmación explícita del cliente en su último mensaje. "
                                      "Pregúntale si confirma el pedido y el total."}
    phone = (args.get("celular") or "").strip() or (ctx.wa_id if ctx.channel == CHANNEL_WHATSAPP else "")
    if not phone:
        return {"ok": False, "error": "Falta el celular de 10 dígitos ligado a su banca móvil. Pídeselo al cliente."}
    # Límite por celular: evita que alguien use la tienda para mandar cobros spam a un tercero.
    digits = payments.normalize_mx_phone(phone) or phone
    if db.increment(f"RATE#push#{digits}#{time.strftime('%Y%m%d%H')}", "RATE", 2 * 3600) > MAX_PUSH_PER_PHONE_PER_HOUR:
        return {"ok": False, "error": "Ya se enviaron varios cobros a ese celular en la última hora. Pide intentar más tarde."}
    try:
        record = payments.send_push(ctx.shop, payments.KIND_DRAFT, draft_id, phone)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    if record.get("status") == payments.PAID:
        return {"ok": True, "estado": "ya_pagado", "pedido": record.get("order_name")}
    return {
        "ok": True,
        "estado": "cobro_enviado",
        "monto": _money(record["amount"]),
        "celular": record.get("phone_masked"),
        "vigencia_minutos": 15,
        "siguiente_paso": "Dile que apruebe la solicitud de cobro CoDi en su app bancaria. Le avisaremos al confirmarse.",
    }


def _tool_consultar(ctx: ToolContext, args: dict) -> dict:
    draft_id = ctx.state.get("current_draft")
    if not draft_id:
        return {"ok": False, "error": "No hay pedido en curso."}
    rec = payments.reconcile(ctx.shop, payments.get_payment(ctx.shop, payments.KIND_DRAFT, draft_id)) or {}
    if rec.get("status") == payments.PAID:
        # El agente se lo dirá en su respuesta: que el aviso automático no se repita.
        from . import notify
        db.claim_once("paid-notice", notify.notice_key(rec), ttl_seconds=30 * 86400)
    return {"ok": True, "estado": rec.get("status"), "pedido": rec.get("order_name") or rec.get("name"),
            "total": _money(rec.get("amount", 0))}


HANDLERS = {
    "buscar_productos": _tool_buscar,
    "enviar_foto_producto": _tool_foto,
    "crear_pedido": _tool_crear_pedido,
    "enviar_cobro_codi": _tool_cobrar,
    "consultar_pago": _tool_consultar,
}


def _run_tool(ctx: ToolContext, name: str, args: dict) -> tuple[str, bool]:
    handler = HANDLERS.get(name)
    if not handler:
        return json.dumps({"error": f"Herramienta desconocida: {name}"}), True
    try:
        result = handler(ctx, args)
        is_error = isinstance(result, dict) and result.get("ok") is False
        return json.dumps(result, ensure_ascii=False, default=str), is_error
    except Exception as exc:  # noqa: BLE001 - el modelo debe ver el error y recuperarse
        log.exception("Error en herramienta %s", name)
        return json.dumps({"error": f"Falló {name}: {exc}"[:500]}, ensure_ascii=False), True


# --- Turno de conversación -------------------------------------------------------

def run_turn(shop: str, wa_id: str, user_text: str, customer_name: str = "",
             phone_number_id: str | None = None, channel: str = CHANNEL_WHATSAPP, on_image=None) -> list[str]:
    """Procesa un mensaje del cliente y regresa los textos de respuesta.

    wa_id identifica la conversación: el número de WhatsApp o "web-<sesión>" en el chat web.
    on_image(url, pie): cómo mostrar fotos fuera de WhatsApp.
    """
    state = _load_state(wa_id)
    messages = list(state.get("messages") or [])
    if state.get("shop") != shop or len(json.dumps(messages, default=str)) > MAX_HISTORY_BYTES:
        messages = []
        state = {"shop": shop}

    shop_item = shopify.get_shop(shop) or {}
    settings = shop_item.get("settings") or {}
    shop_name = settings.get("display_name") or state.get("shop_name")
    if not shop_name:
        shop_name = shopify.shop_info(shop).get("name", shop)
        state["shop_name"] = shop_name

    ctx = ToolContext(shop, wa_id, state, settings, phone_number_id, channel, on_image)
    ctx.last_user_text = user_text

    messages.append({"role": "user", "content": user_text})
    events = state.pop("pending_events", None)
    if events:
        messages.append({"role": "system", "content": "Novedades desde el último mensaje: " + " | ".join(events)})

    system = system_prompt(shop_name, settings, customer_name or state.get("customer_name", ""), wa_id[-4:], channel)
    if customer_name:
        state["customer_name"] = customer_name

    replies: list[str] = []
    response = None
    for _ in range(MAX_TOOL_ROUNDS):
        response = client().beta.messages.create(
            model=MODEL,
            max_tokens=4000,
            system=system,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": "low"},
            cache_control={"type": "ephemeral"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        messages.append({"role": "assistant", "content": [b.to_dict() for b in response.content]})

        if response.stop_reason == "refusal":
            replies = ["Perdón, con eso no te puedo ayudar. ¿Te ayudo con algún producto de la tienda?"]
            break
        if response.stop_reason == "pause_turn":
            continue
        if response.stop_reason != "tool_use":
            break

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            content, is_error = _run_tool(ctx, block.name, dict(block.input))
            result = {"type": "tool_result", "tool_use_id": block.id, "content": content}
            if is_error:
                result["is_error"] = True
            results.append(result)
        messages.append({"role": "user", "content": results})

    if not replies and response is not None:
        text = "\n\n".join(b.text for b in response.content if b.type == "text").strip()
        if text:
            replies = [text]
    if not replies:
        replies = ["Dame un momento, ¿me repites qué necesitas? 🙏"]

    # Si el historial terminó con tool_results sin respuesta, lo cerramos para mantenerlo válido.
    if messages and messages[-1]["role"] == "user" and isinstance(messages[-1]["content"], list):
        messages.append({"role": "assistant", "content": replies[0]})

    state["messages"] = messages
    _save_state(wa_id, state)
    return replies
