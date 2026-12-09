"""Acceso a DynamoDB (tabla única).

Esquema de llaves:
  SHOP#{shop}          META                     -> instalación (token de Shopify, ajustes)
  SHOP#{shop}          PAY#{kind}#{id}          -> un cobro CoDi (kind = order | draft)
  SHOP#{shop}          STATS                    -> contadores para el dashboard
  CONV#{wa_id}         STATE                    -> historial del agente de WhatsApp
  LOCK#{name}          LOCK                     -> candado con TTL
  DEDUP#{namespace}#{id} DEDUP                  -> idempotencia de webhooks (TTL)
"""
import json
import os
import time
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

_table = None


def table():
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def to_dynamo(value):
    """Convierte floats a Decimal (DynamoDB no acepta float)."""
    def _enc(o):
        if isinstance(o, Decimal):
            return float(o)
        raise TypeError(f"No serializable: {type(o)}")

    return json.loads(json.dumps(value, default=_enc), parse_float=Decimal)


def json_default(o):
    """Para json.dumps de datos leídos de DynamoDB: Decimal -> int o float."""
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"No serializable: {type(o)}")


def from_dynamo(value):
    """Convierte los Decimal que regresa DynamoDB a int/float nativos."""
    return json.loads(json.dumps(value, default=json_default))


def get(pk: str, sk: str) -> dict | None:
    return table().get_item(Key={"pk": pk, "sk": sk}, ConsistentRead=True).get("Item")


def put(item: dict, condition: str | None = None) -> bool:
    kwargs = {"Item": to_dynamo(item)}
    if condition:
        kwargs["ConditionExpression"] = condition
    try:
        table().put_item(**kwargs)
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def update(pk: str, sk: str, values: dict, condition: str | None = None, condition_values: dict | None = None) -> bool:
    names = {f"#k{i}": k for i, k in enumerate(values)}
    vals = {f":v{i}": v for i, v in enumerate(values.values())}
    expr = "SET " + ", ".join(f"#k{i} = :v{i}" for i in range(len(values)))
    if condition_values:
        vals.update(condition_values)
    kwargs = {
        "Key": {"pk": pk, "sk": sk},
        "UpdateExpression": expr,
        "ExpressionAttributeNames": names,
        "ExpressionAttributeValues": to_dynamo(vals),
    }
    if condition:
        kwargs["ConditionExpression"] = condition
    try:
        table().update_item(**kwargs)
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def add_counters(pk: str, sk: str, counters: dict) -> None:
    names = {f"#c{i}": k for i, k in enumerate(counters)}
    vals = {f":c{i}": v for i, v in enumerate(counters.values())}
    table().update_item(
        Key={"pk": pk, "sk": sk},
        UpdateExpression="ADD " + ", ".join(f"#c{i} :c{i}" for i in range(len(counters))),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=to_dynamo(vals),
    )


def increment(pk: str, sk: str, ttl_seconds: int) -> int:
    """Contador atómico con caducidad (para límites de uso)."""
    resp = table().update_item(
        Key={"pk": pk, "sk": sk},
        UpdateExpression="ADD #n :one SET #t = if_not_exists(#t, :ttl)",
        ExpressionAttributeNames={"#n": "n", "#t": "ttl"},
        ExpressionAttributeValues={":one": 1, ":ttl": int(time.time()) + ttl_seconds},
        ReturnValues="UPDATED_NEW",
    )
    return int(resp["Attributes"]["n"])


def query_prefix(pk: str, sk_prefix: str, limit: int = 200) -> list[dict]:
    resp = table().query(
        KeyConditionExpression=Key("pk").eq(pk) & Key("sk").begins_with(sk_prefix),
        Limit=limit,
        ScanIndexForward=False,
    )
    return resp.get("Items", [])


def delete(pk: str, sk: str) -> None:
    table().delete_item(Key={"pk": pk, "sk": sk})


def claim_once(namespace: str, ident: str, ttl_seconds: int = 7 * 24 * 3600) -> bool:
    """True la primera vez que se ve (namespace, ident); False si ya se procesó."""
    return put(
        {"pk": f"DEDUP#{namespace}#{ident}", "sk": "DEDUP", "ttl": int(time.time()) + ttl_seconds},
        condition="attribute_not_exists(pk)",
    )


def release_claim(namespace: str, ident: str) -> None:
    delete(f"DEDUP#{namespace}#{ident}", "DEDUP")


def acquire_lock(name: str, seconds: int = 120, wait: float = 25.0) -> bool:
    deadline = time.time() + wait
    while True:
        if _try_lock(name, int(time.time()), seconds):
            return True
        if time.time() > deadline:
            return False
        time.sleep(0.7)


def _try_lock(name: str, now: int, seconds: int) -> bool:
    try:
        table().put_item(
            Item={"pk": f"LOCK#{name}", "sk": "LOCK", "ttl": now + seconds, "expires": now + seconds},
            ConditionExpression="attribute_not_exists(pk) OR expires < :now",
            ExpressionAttributeValues={":now": now},
        )
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def release_lock(name: str) -> None:
    delete(f"LOCK#{name}", "LOCK")
