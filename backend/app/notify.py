"""Avisa al cliente, una sola vez, que su pago CoDi se recibió (por el canal donde compró)."""
import logging

from . import agent, webchat, whatsapp

log = logging.getLogger()


def _money(amount) -> str:
    return f"${float(amount):,.2f} MXN"


def notice_key(record: dict) -> str:
    return f"{record.get('pk')}#{record.get('sk')}"


def payment_received(record: dict | None) -> None:
    """Best effort: nunca lanza excepción (el pago ya quedó registrado)."""
    from . import db
    if not record or record.get("status") != "PAID" or not record.get("conversation"):
        return
    channel = record.get("channel")
    if channel not in ("whatsapp", "web"):
        return
    if not db.claim_once("paid-notice", notice_key(record), ttl_seconds=30 * 86400):
        return
    conv = record["conversation"]
    order = record.get("order_name") or record.get("name")
    try:
        agent.add_conversation_event(conv, f"El cliente pagó con CoDi. Pedido {order} confirmado y pagado; ya se le avisó.")
        text = (f"✅ *¡Pago recibido!* Gracias por tu compra.\n"
                f"Tu pedido *{order}* por {_money(record['amount'])} está confirmado. "
                f"La tienda te contactará para la entrega 📦")
        if channel == "web":
            webchat.post(conv, "assistant", text)
        else:
            whatsapp.send_text(conv, text)
    except Exception:  # noqa: BLE001
        log.exception("No se pudo avisar del pago de %s", record.get("name"))
