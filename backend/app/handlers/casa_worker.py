"""Corre un turno del asistente de la lista del súper (invocación asíncrona desde la app de la casa)."""
import logging
import time

from .. import casa, casa_agent, db

log = logging.getLogger()

ERROR_TEXT = "Uy, tuve un problema técnico 😅 ¿Me lo repiten en un momento? Mientras, pueden agregar a mano en la Lista."


def handler(event, context):
    cid, pid = event["casa"], event.get("pid", "")
    lock = f"casa-agent-{cid}"
    # Un turno a la vez por casa: si llegan varios mensajes seguidos, el siguiente turno los contesta juntos.
    if not db.acquire_lock(lock, seconds=110, wait=75):
        log.warning("Casa %s ocupada; el mensaje se contestará en el siguiente turno", cid)
        return {"ok": False}
    try:
        try:
            reply = casa_agent.run_turn(cid, pid)
        except Exception:  # noqa: BLE001
            log.exception("El asistente falló en la casa %s", cid)
            reply = ERROR_TEXT
        if reply:
            casa.post(cid, "assistant", reply)
        db.update(casa._pk(cid), "META", {"typing_until": 0})
    finally:
        db.release_lock(lock)
    return {"ok": True, "at": int(time.time())}
