"""Corre un turno del agente vendedor (invocación asíncrona desde el webhook de WhatsApp)."""
import logging

from .. import agent, db, whatsapp

log = logging.getLogger()


def handler(event, context):
    wa_id = event["wa_id"]
    shop = event.get("shop")
    pnid = event.get("phone_number_id")
    if not shop:
        log.error("No hay tienda asociada al número de WhatsApp %s", pnid)
        return {"ok": False}

    # Un turno a la vez por conversación (si el cliente manda varios mensajes seguidos).
    if not db.acquire_lock(f"conv-{wa_id}", seconds=170, wait=60):
        log.warning("Conversación %s ocupada; se descarta el mensaje %s", wa_id, event.get("message_id"))
        return {"ok": False}
    try:
        replies = agent.run_turn(shop, wa_id, event["text"], event.get("name", ""), pnid)
    except Exception:  # noqa: BLE001
        log.exception("El agente falló en la conversación %s", wa_id)
        replies = ["Uy, tuve un problema técnico 😅 ¿Me lo repites en un momento?"]
    finally:
        db.release_lock(f"conv-{wa_id}")
    for text in replies:
        whatsapp.send_text(wa_id, text, pnid)
    return {"ok": True}
