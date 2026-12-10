"""Creación de pedidos por agentes (WhatsApp o MCP): borrador en Shopify + registro de cobro CoDi."""
from decimal import Decimal

from . import payments, shopify

CHANNEL_LABEL = {"whatsapp": "WhatsApp + CoDi (agente IA)", "mcp": "Asistente de IA (MCP) + CoDi",
                 "web": "Chat web + CoDi (agente IA)"}


class OrderInputError(ValueError):
    pass


def money(amount) -> str:
    return f"${Decimal(str(amount)):,.2f} MXN"


DELIVERY_LABEL = {
    "envio": "Envío a domicilio",
    "recoger": "Recoger en tienda",
    "coordinar": "Por coordinar con la tienda",
}


def asks_address(settings: dict) -> bool:
    """Por defecto no se pide dirección: la tienda coordina la entrega con el cliente después del pago."""
    return str(settings.get("ask_address", "")).strip().lower() in ("si", "sí", "1", "true", "yes")


def create_agent_order(shop: str, settings: dict, *, items: list, customer_name: str, delivery: str,
                       address: str, notes: str, channel: str, contact: str = "", conversation: str = "") -> tuple[dict, dict]:
    """Crea el borrador con envío según los ajustes de la tienda. Regresa (draft, resumen)."""
    items = [i for i in items if int(i.get("cantidad", 0)) > 0]
    if not items:
        raise OrderInputError("El pedido no tiene artículos.")
    if not asks_address(settings):
        delivery, address = "coordinar", ""
    elif delivery not in ("envio", "recoger"):
        raise OrderInputError("Esta tienda necesita saber la entrega: 'envio' (con dirección) o 'recoger'.")
    address = (address or "").strip()
    if delivery == "envio" and len(address) < 10:
        raise OrderInputError("Falta la dirección completa de envío (calle, número, colonia, ciudad, CP).")
    if delivery == "recoger" and not settings.get("pickup_address"):
        raise OrderInputError("Esta tienda no tiene recolección; solo envío a domicilio.")

    currency = shopify.shop_info(shop).get("currencyCode", "MXN")
    attrs = [
        {"key": "Canal", "value": CHANNEL_LABEL.get(channel, channel)},
        {"key": "Entrega", "value": DELIVERY_LABEL[delivery]},
    ]
    if contact:
        attrs.append({"key": "Contacto", "value": contact[:255]})
    if address:
        attrs.append({"key": "Dirección de envío", "value": address[:255]})

    draft_input = {
        "lineItems": [{"variantId": i["variant_id"], "quantity": int(i["cantidad"])} for i in items],
        "note": "\n".join(filter(None, [
            f"Cliente: {customer_name}",
            f"Dirección: {address}" if address else f"Entrega: {DELIVERY_LABEL[delivery]}",
            notes,
        ])),
        "customAttributes": attrs,
        "tags": ["codi", channel, "agente-ia"],
    }

    shipping = Decimal(str(settings.get("shipping_flat", "99") or "0"))
    free_over = Decimal(str(settings.get("free_shipping_over", "0") or "0"))
    if delivery == "envio":
        draft_input["shippingLine"] = {
            "title": "Envío estándar",
            "priceWithCurrency": {"amount": str(shipping), "currencyCode": currency},
        }
    draft = shopify.create_draft_order(shop, draft_input)

    subtotal = Decimal(draft["subtotalPriceSet"]["shopMoney"]["amount"])
    if delivery == "envio" and free_over > 0 and subtotal >= free_over and shipping > 0:
        shopify.delete_draft_order(shop, draft["id"])
        draft_input["shippingLine"] = {"title": "Envío gratis", "priceWithCurrency": {"amount": "0", "currencyCode": currency}}
        draft = shopify.create_draft_order(shop, draft_input)

    payments.create_draft_payment(shop, draft, channel=channel, conversation=conversation)
    summary = {
        "pedido": draft["name"],
        "articulos": [
            {"producto": li["title"], "variante": li.get("variantTitle"), "cantidad": li["quantity"],
             "precio_unitario": money(li["originalUnitPriceSet"]["shopMoney"]["amount"])}
            for li in draft["lineItems"]["nodes"]
        ],
        "subtotal": money(draft["subtotalPriceSet"]["shopMoney"]["amount"]),
        "envio": money(draft["totalShippingPriceSet"]["shopMoney"]["amount"]),
        "total": money(draft["totalPriceSet"]["shopMoney"]["amount"]),
    }
    return draft, summary
