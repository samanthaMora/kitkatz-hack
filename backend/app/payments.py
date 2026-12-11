"""Lógica central de cobros CoDi, compartida por el checkout, el agente de WhatsApp y MCP.

Un "pago" es un registro en DynamoDB ligado a un pedido (order) o a un borrador (draft) de Shopify.
El webhook de pey confirma el cobro y aquí se marca el pedido como pagado en Shopify.
"""
import logging
import re
import secrets as pysecrets
import time
from decimal import Decimal

from . import config, db, pey, shopify

log = logging.getLogger()

KIND_ORDER = "order"
KIND_DRAFT = "draft"
PENDING = "PENDING"
PAID = "PAID"

# Comisión típica de tarjeta en México (3.6% + $3 MXN, + IVA): para mostrar el ahorro.
CARD_FEE_PCT = Decimal("0.036")
CARD_FEE_FIXED = Decimal("3")
IVA = Decimal("1.16")


def card_fee(amount: Decimal) -> Decimal:
    return ((amount * CARD_FEE_PCT + CARD_FEE_FIXED) * IVA).quantize(Decimal("0.01"))


class OrderNotReady(Exception):
    """El pedido aún no existe en el Admin API (pasa justo después del checkout)."""


# --- Credenciales de pey por tienda ---------------------------------------------

def pey_credentials(shop: str) -> tuple[str, str]:
    item = shopify.get_shop(shop) or {}
    settings = item.get("settings") or {}
    api_key = settings.get("pey_api_key") or config.secret("pey_api_key")
    webhook_secret = settings.get("pey_webhook_secret") or config.secret("pey_webhook_secret")
    return api_key, webhook_secret


def pey_webhook_url(shop: str) -> str:
    return f"{config.public_base_url()}/webhooks/pey/{shop}"


# --- Utilidades ----------------------------------------------------------------

def _pk(shop: str) -> str:
    return f"SHOP#{shop}"


def _sk(kind: str, ident: str) -> str:
    return f"PAY#{kind}#{shopify.numeric_id(ident)}"


def get_payment(shop: str, kind: str, ident: str) -> dict | None:
    return db.get(_pk(shop), _sk(kind, ident))


def normalize_mx_phone(phone: str) -> str:
    """Regresa 10 dígitos (formato que pide CoDi) o '' si no es válido."""
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("521") and len(digits) == 13:
        digits = digits[3:]
    elif digits.startswith("52") and len(digits) == 12:
        digits = digits[2:]
    return digits if len(digits) == 10 else ""


def mask_phone(phone: str) -> str:
    return f"•••• {phone[-4:]}" if phone else ""


def is_codi_gateway(gateway_names: list[str]) -> bool:
    return any("codi" in (g or "").lower() for g in gateway_names or [])


def is_cod_gateway(gateway_names: list[str]) -> bool:
    """"Paga al recibir con CoDi": el cobro se hace en la puerta, al entregar el paquete."""
    return any("codi" in (g or "").lower() and any(w in (g or "").lower() for w in ("recibir", "entrega"))
               for g in gateway_names or [])


def public_view(record: dict | None) -> dict | None:
    """Lo que puede ver el comprador (extensión de checkout, MCP)."""
    if not record:
        return None
    return {
        "status": record.get("status"),
        "name": record.get("name"),
        "order_name": record.get("order_name"),
        "amount": record.get("amount"),
        "currency": record.get("currency", "MXN"),
        "qr_string": record.get("qr_string"),
        "push_sent_to": record.get("phone_masked"),
        "mode": record.get("mode", "now"),
        "cod_phone": mask_phone(record.get("cod_phone", "")),
        "delivered": bool(record.get("delivered_at")),
        "paid_at": record.get("paid_at"),
        "created_at": record.get("created_at"),
    }


# --- Crear cobros --------------------------------------------------------------

def ensure_order_payment(shop: str, gid: str) -> dict | None:
    """Para un pedido del checkout: crea (una sola vez) el QR CoDi por el saldo pendiente.

    Regresa None si el pedido no usó el método de pago CoDi.
    """
    existing = get_payment(shop, KIND_ORDER, gid)
    if existing:
        return existing

    order = shopify.get_order(shop, gid)
    if not order:
        raise OrderNotReady(gid)
    if not is_codi_gateway(order.get("paymentGatewayNames")):
        return None
    cod = is_cod_gateway(order.get("paymentGatewayNames"))

    money = order["totalOutstandingSet"]["shopMoney"]
    amount = Decimal(money["amount"])
    already_paid = order.get("displayFinancialStatus") == "PAID" or amount <= 0
    api_key, _ = pey_credentials(shop)
    now = int(time.time())
    record = {
        "pk": _pk(shop),
        "sk": _sk(KIND_ORDER, order["id"]),
        "kind": KIND_ORDER,
        "ref_gid": order["id"],
        "name": order["name"],
        "order_name": order["name"],
        "order_gid": order["id"],
        "amount": str(amount if not already_paid else Decimal(order["totalPriceSet"]["shopMoney"]["amount"])),
        "currency": money["currencyCode"],
        "channel": "puerta" if cod else "checkout",
        "status": PAID if already_paid else PENDING,
        "created_at": now,
        "items": [f"{li['quantity']} × {li['title']}" for li in (order.get("lineItems") or {}).get("nodes", [])][:10],
    }
    if cod:
        # Sin QR en el checkout: se cobra al entregar. La etiqueta del paquete lleva este token.
        record["mode"] = "cod"
        record["delivery_token"] = "ent_" + pysecrets.token_urlsafe(16)
    if not already_paid and not cod:
        qr = pey.create_qr(
            api_key,
            float(amount),
            concept=f"Pedido {order['name']}",
            num_ref=pey.num_ref_from(order["name"]),
            metadata={"shop": shop, "kind": KIND_ORDER, "ref": shopify.numeric_id(order["id"]), "channel": "checkout"},
            expiration=24 * 3600,
        )
        record["qr_id"] = qr["id"]
        record["qr_string"] = qr["qrString"]
    if not db.put(record, condition="attribute_not_exists(pk)"):
        # Otra invocación lo creó al mismo tiempo: usamos el suyo.
        return get_payment(shop, KIND_ORDER, gid)
    if cod:
        db.put({"pk": f"DELIVERY#{record['delivery_token']}", "sk": "META", "shop": shop, "order_gid": order["id"]})
    return record


# --- Pago al recibir -----------------------------------------------------------

DOOR_QR_TTL = 10 * 60


def delivery(token: str) -> tuple[str, dict]:
    """Token de la etiqueta -> (tienda, cobro). ValueError si no existe."""
    ref = db.get(f"DELIVERY#{token}", "META") if str(token).startswith("ent_") else None
    record = get_payment(ref["shop"], KIND_ORDER, ref["order_gid"]) if ref else None
    if not record:
        raise ValueError("Etiqueta no encontrada")
    return ref["shop"], record


def door_qr(shop: str, record: dict) -> dict:
    """QR CoDi de corta vigencia para mostrar en el celular del repartidor."""
    if record.get("status") == PAID:
        return record
    now = int(time.time())
    if record.get("qr_string") and now - int(record.get("qr_created_at") or 0) < DOOR_QR_TTL - 60:
        return record
    api_key, _ = pey_credentials(shop)
    qr = pey.create_qr(
        api_key, float(Decimal(record["amount"])),
        concept=f"Pedido {record['name']}",
        num_ref=pey.num_ref_from(record["name"]),
        metadata={"shop": shop, "kind": KIND_ORDER, "ref": shopify.numeric_id(record["ref_gid"]), "channel": "puerta"},
        expiration=DOOR_QR_TTL,
    )
    qr_ids = list(record.get("qr_ids") or []) + [qr["id"]]
    values = {"qr_id": qr["id"], "qr_ids": qr_ids, "qr_string": qr["qrString"], "qr_created_at": now}
    db.update(record["pk"], record["sk"], values)
    record.update(values)
    return record


def door_started(record: dict) -> None:
    """Marca cuándo empezó el cobro en la puerta (para medir cuánto tardó el cliente en pagar)."""
    if not record.get("door_started_at"):
        now = int(time.time())
        db.update(record["pk"], record["sk"], {"door_started_at": now})
        record["door_started_at"] = now


def send_push(shop: str, kind: str, ident: str, phone: str) -> dict:
    """Envía la solicitud de cobro CoDi a la app bancaria del teléfono indicado."""
    record = get_payment(shop, kind, ident)
    if not record:
        raise ValueError("No existe el cobro")
    if record.get("status") == PAID:
        return record
    phone10 = normalize_mx_phone(phone)
    if not phone10:
        raise ValueError("El celular debe tener 10 dígitos")
    api_key, _ = pey_credentials(shop)
    resp = pey.create_push(
        api_key,
        float(Decimal(record["amount"])),
        phone=phone10,
        concept=f"Pedido {record['name']}",
        num_ref=pey.num_ref_from(record["name"]),
        metadata={"shop": shop, "kind": kind, "ref": shopify.numeric_id(ident), "channel": record.get("channel", "")},
        expiration=15 * 60,
    )
    push_ids = list(record.get("push_tx_ids") or []) + [resp.get("transactionId")]
    db.update(record["pk"], record["sk"], {
        "push_tx_ids": push_ids,
        "phone_masked": mask_phone(phone10),
        "push_sent_at": int(time.time()),
    })
    record.update({"push_tx_ids": push_ids, "phone_masked": mask_phone(phone10)})
    return record


def create_draft_payment(shop: str, draft: dict, channel: str, conversation: str = "") -> dict:
    """Registra el cobro de un borrador creado por un agente (WhatsApp o MCP)."""
    money = draft["totalPriceSet"]["shopMoney"]
    record = {
        "pk": _pk(shop),
        "sk": _sk(KIND_DRAFT, draft["id"]),
        "kind": KIND_DRAFT,
        "ref_gid": draft["id"],
        "name": draft["name"],
        "amount": money["amount"],
        "currency": money["currencyCode"],
        "channel": channel,
        "conversation": conversation,
        "status": PENDING,
        "created_at": int(time.time()),
        "items": [
            f"{li['quantity']}× {li['title']}" + (f" ({li['variantTitle']})" if li.get("variantTitle") else "")
            for li in draft.get("lineItems", {}).get("nodes", [])
        ],
    }
    db.put(record)
    return record


# --- Confirmación (webhook de pey) ---------------------------------------------

def our_metadata(payload: dict) -> dict:
    """La metadata que nosotros mandamos al crear el cobro.

    pey la regresa anidada en metadata.externalMetadata (junto a sus propios datos:
    banco, clave de rastreo...). Se acepta también plana por compatibilidad.
    """
    meta = payload.get("metadata") or {}
    return meta.get("externalMetadata") or meta


RECONCILE_EVERY = 8  # segundos entre consultas a pey por cobro


def reconcile(shop: str, record: dict | None) -> dict | None:
    """Red de seguridad si un webhook se pierde: pregunta a pey si el cobro ya se pagó."""
    if not record or record.get("status") == PAID:
        return record
    now = int(time.time())
    if now - int(record.get("reconciled_at") or 0) < RECONCILE_EVERY:
        return record
    db.update(record["pk"], record["sk"], {"reconciled_at": now})
    record["reconciled_at"] = now
    api_key, _ = pey_credentials(shop)
    paid = []
    try:
        for qr_id in dict.fromkeys([*(record.get("qr_ids") or []), record.get("qr_id")]):
            if qr_id:
                paid += [t for t in pey.list_qr_payments(api_key, qr_id) if t.get("status") == "PAID"]
        for tx_id in record.get("push_tx_ids") or []:
            if tx_id:
                tx = pey.get_transaction(api_key, tx_id)
                if tx.get("status") == "PAID":
                    paid.append(tx)
    except pey.PeyError as exc:
        log.warning("No se pudo conciliar %s con pey: %s", record.get("name"), exc)
        return record
    if not paid:
        return record
    ref = record["sk"].rsplit("#", 1)[-1]
    total = sum(Decimal(str(t.get("amount") or 0)) for t in paid)
    log.info("Conciliación: %s pagado en pey sin webhook procesado", record.get("name"))
    return handle_payment_received(shop, {
        "amount": str(total),
        "metadata": {"shop": shop, "kind": record["kind"], "ref": ref},
    }) or record


def handle_payment_received(shop: str, payload: dict) -> dict | None:
    """Procesa un pago recibido. Idempotente: si ya está pagado, no hace nada."""
    meta = our_metadata(payload)
    kind = meta.get("kind")
    ref = meta.get("ref")
    if meta.get("shop") != shop or kind not in (KIND_ORDER, KIND_DRAFT) or not ref:
        # Sin registrar la metadata completa: trae datos bancarios del pagador.
        log.info("Webhook de pey sin metadata nuestra, se ignora (llaves: %s)", sorted(meta))
        return None

    record = get_payment(shop, kind, ref)
    if not record:
        log.warning("Pago recibido para un cobro desconocido: %s/%s", kind, ref)
        return None
    if record.get("status") == PAID:
        log.info("Cobro %s ya estaba pagado (pago duplicado de %s)", record["name"], payload.get("amount"))
        return record

    paid_amount = Decimal(str(payload.get("amount", "0")))
    expected = Decimal(str(record["amount"]))
    if paid_amount + Decimal("0.01") < expected:
        log.warning("Pago incompleto en %s: %s de %s", record["name"], paid_amount, expected)
        db.update(record["pk"], record["sk"], {"last_partial_amount": str(paid_amount)})
        return record

    # 1) Shopify primero: si falla, respondemos error y pey reintenta.
    if kind == KIND_ORDER:
        order = shopify.mark_order_paid(shop, record["ref_gid"])
        order_name, order_id = order.get("name", record["name"]), order.get("id", record["ref_gid"])
    else:
        order = shopify.complete_draft_order(shop, record["ref_gid"])
        order_name, order_id = order["name"], order["id"]

    # 2) Registro local (condicional: solo una invocación gana).
    now = int(time.time())
    won = db.update(
        record["pk"], record["sk"],
        {
            "status": PAID,
            "paid_at": now,
            "paid_amount": str(paid_amount),
            "order_name": order_name,
            "order_gid": order_id,
            "pey_transaction_id": payload.get("transactionId", ""),
            "seconds_to_pay": now - int(record.get("door_started_at") or record.get("created_at", now)),
            "cod_phone": "",  # ya no hace falta guardar el celular completo
        },
        condition="#k0 <> :paid",
        condition_values={":paid": PAID},
    )
    record.update({"status": PAID, "paid_at": now, "order_name": order_name, "order_gid": order_id})
    if won:
        db.add_counters(_pk(shop), "STATS", {
            "paid_count": 1,
            "paid_total": expected,
            "fees_saved": card_fee(expected),
            f"channel_{record.get('channel', 'otro')}": 1,
        })
    return record if won else None


def recent_payments(shop: str, limit: int = 50) -> list[dict]:
    items = db.query_prefix(_pk(shop), "PAY#", limit=200)
    items.sort(key=lambda r: int(r.get("paid_at") or r.get("created_at") or 0), reverse=True)
    out = []
    for r in items[:limit]:
        out.append({
            "name": r.get("order_name") or r.get("name"),
            "kind": r.get("kind"),
            "channel": r.get("channel"),
            "status": r.get("status"),
            "amount": r.get("amount"),
            "currency": r.get("currency", "MXN"),
            "items": r.get("items") or [],
            "created_at": r.get("created_at"),
            "paid_at": r.get("paid_at"),
            "seconds_to_pay": r.get("seconds_to_pay"),
            "mode": r.get("mode", "now"),
            "delivery_token": r.get("delivery_token"),
            "delivered_at": r.get("delivered_at"),
            "refused_at": r.get("refused_at"),
            "cod_phone_set": bool(r.get("cod_phone")),
        })
    return out


def stats(shop: str) -> dict:
    s = db.get(_pk(shop), "STATS") or {}
    return {
        "paid_count": s.get("paid_count", 0),
        "paid_total": s.get("paid_total", 0),
        "fees_saved": s.get("fees_saved", 0),
        "by_channel": {
            "checkout": s.get("channel_checkout", 0),
            "whatsapp": s.get("channel_whatsapp", 0),
            "mcp": s.get("channel_mcp", 0),
            "puerta": s.get("channel_puerta", 0),
            "web": s.get("channel_web", 0),
            "grupo": s.get("channel_grupo", 0),
        },
    }
