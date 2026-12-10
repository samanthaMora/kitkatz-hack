"""Corre un turno del agente vendedor (invocación asíncrona desde WhatsApp o el chat web)."""
import logging

from .. import agent, db, webchat, whatsapp

log = logging.getLogger()

ERROR_TEXT = "Uy, tuve un problema técnico 😅 ¿Me lo repites en un momento?"


def handler(event, context):
    wa_id = event["wa_id"]
    shop = event.get("shop")
    channel = event.get("channel") or agent.CHANNEL_WHATSAPP
    pnid = event.get("phone_number_id")
    if not shop:
        log.error("No hay tienda asociada al número de WhatsApp %s", pnid)
        return {"ok": False}

    if channel == agent.CHANNEL_WEB:
        def deliver(text):
            webchat.post(wa_id, "assistant", text)

        def on_image(url, caption):
            webchat.post(wa_id, "assistant", caption, image=url)
    else:
        def deliver(text):
            whatsapp.send_text(wa_id, text, pnid)
        on_image = None

    # Un turno a la vez por conversación (si el cliente manda varios mensajes seguidos).
    if not db.acquire_lock(f"conv-{wa_id}", seconds=170, wait=60):
        log.warning("Conversación %s ocupada; se descarta el mensaje %s", wa_id, event.get("message_id"))
        if channel == agent.CHANNEL_WEB:
            deliver("Sigo trabajando en tu mensaje anterior 🙏 Dame un momento y vuelve a escribirme.")
        return {"ok": False}
    try:
        replies = agent.run_turn(shop, wa_id, event["text"], event.get("name", ""), pnid,
                                 channel=channel, on_image=on_image)
    except Exception:  # noqa: BLE001
        log.exception("El agente falló en la conversación %s", wa_id)
        replies = [ERROR_TEXT]
    finally:
        db.release_lock(f"conv-{wa_id}")
    for text in replies:
        deliver(text)
    if not replies and channel == agent.CHANNEL_WEB:
        deliver("Listo 👍")
    return {"ok": True}
