"""Buzón del chat web: mensajes de la conversación guardados en DynamoDB y leídos por sondeo (polling)."""
import time

from boto3.dynamodb.conditions import Key

from . import db

MESSAGE_TTL = 7 * 24 * 3600
ROLES = {"user", "assistant", "system"}


def conversation_id(session: str) -> str:
    return f"web-{session}"


def _pk(conv: str) -> str:
    return f"CHATMSG#{conv}"


def post(conv: str, role: str, text: str = "", image: str = "") -> str:
    """Agrega un mensaje y regresa su id (ordenable por tiempo)."""
    assert role in ROLES
    sk = f"{time.time_ns():020d}"
    item = {"pk": _pk(conv), "sk": sk, "role": role, "text": text[:4000],
            "ttl": int(time.time()) + MESSAGE_TTL}
    if image:
        item["image"] = image
    db.put(item)
    return sk


def since(conv: str, after: str = "", limit: int = 100) -> list[dict]:
    """Mensajes posteriores a `after` (vacío = toda la conversación), del más viejo al más nuevo."""
    cond = Key("pk").eq(_pk(conv))
    if after:
        cond = cond & Key("sk").gt(after)
    resp = db.table().query(KeyConditionExpression=cond, Limit=limit, ScanIndexForward=True)
    return [{"id": i["sk"], "role": i["role"], "text": i.get("text", ""), "image": i.get("image", "")}
            for i in resp.get("Items", [])]
