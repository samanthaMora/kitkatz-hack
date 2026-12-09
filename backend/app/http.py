"""Utilidades para eventos de API Gateway HTTP API (payload v2)."""
import base64
import json
import logging
from decimal import Decimal

log = logging.getLogger()
log.setLevel(logging.INFO)


class HttpError(Exception):
    def __init__(self, status: int, message: str, code: str = "error"):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


def _default(o):
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"No serializable: {type(o)}")


def raw_body(event) -> bytes:
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        return base64.b64decode(body)
    return body.encode("utf-8")


def json_body(event) -> dict:
    data = raw_body(event)
    if not data:
        return {}
    try:
        parsed = json.loads(data)
    except json.JSONDecodeError as exc:
        raise HttpError(400, "JSON inválido", "invalid_json") from exc
    if not isinstance(parsed, dict):
        raise HttpError(400, "Se esperaba un objeto JSON", "invalid_json")
    return parsed


def headers(event) -> dict:
    return {k.lower(): v for k, v in (event.get("headers") or {}).items()}


def query(event) -> dict:
    return event.get("queryStringParameters") or {}


def method(event) -> str:
    return event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()


def path(event) -> str:
    return event.get("rawPath", "/")


def bearer_token(event) -> str:
    auth = headers(event).get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return ""


CORS = {
    "access-control-allow-origin": "*",
    "access-control-allow-headers": "authorization, content-type",
}


def respond(status: int, payload=None, extra_headers: dict | None = None) -> dict:
    h = {"content-type": "application/json", **CORS}
    if extra_headers:
        h.update(extra_headers)
    return {
        "statusCode": status,
        "headers": h,
        "body": "" if payload is None else json.dumps(payload, default=_default, ensure_ascii=False),
    }


def html(body: str, status: int = 200, extra_headers: dict | None = None) -> dict:
    h = {"content-type": "text/html; charset=utf-8"}
    if extra_headers:
        h.update(extra_headers)
    return {"statusCode": status, "headers": h, "body": body}


def text(body: str, status: int = 200) -> dict:
    return {"statusCode": status, "headers": {"content-type": "text/plain"}, "body": body}


def safe(fn):
    """Decorador: convierte HttpError y excepciones en respuestas JSON, con log."""

    def wrapper(event, context):
        try:
            return fn(event, context)
        except HttpError as err:
            log.warning("HttpError %s %s: %s", err.status, err.code, err.message)
            return respond(err.status, {"error": {"code": err.code, "message": err.message}})
        except Exception:  # noqa: BLE001
            log.exception("Error no controlado")
            return respond(500, {"error": {"code": "internal", "message": "Error interno"}})

    return wrapper
