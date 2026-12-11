"""App embebida en Shopify Admin + API del panel + pantalla en vivo para la demo.

GET  /app                      -> HTML del panel (App Bridge)
GET  /api/admin/overview       -> estadísticas, pagos recientes, ajustes y URLs de configuración
POST /api/admin/settings       -> guarda ajustes de la tienda
POST /api/admin/test-pey       -> valida la API key de pey creando un QR sin monto
GET  /live/{shop}?t=TOKEN      -> pantalla en vivo (para proyectar en la demo)
GET  /api/live/{shop}?t=TOKEN  -> datos de la pantalla en vivo
"""
import hmac
import logging
import secrets as pysecrets
import time
from decimal import Decimal, InvalidOperation

from .. import casa_pages, config, db, directory, groups, http, payments, pey, shopify, web, whatsapp
from ..http import HttpError

log = logging.getLogger()

EDITABLE = {
    "pey_api_key", "pey_webhook_secret", "display_name", "shipping_flat", "free_shipping_over",
    "pickup_address", "agent_instructions", "whatsapp_number", "whatsapp_join_code", "ask_address",
    "directory", "directory_description", "slug", "kind",
}
SECRET_FIELDS = {"pey_api_key", "pey_webhook_secret"}
MONEY_FIELDS = {"shipping_flat", "free_shipping_over"}


def _mask(value: str) -> str:
    return f"••••{value[-4:]}" if value else ""


def _authed_shop(event) -> tuple[str, dict]:
    token = http.bearer_token(event)
    claims = shopify.verify_session_token(token)
    shop = claims["shop"]
    item = shopify.ensure_installed(shop, token)
    settings = item.get("settings") or {}
    if not settings.get("live_token"):
        settings["live_token"] = pysecrets.token_urlsafe(16)
        db.update(f"SHOP#{shop}", "META", {"settings": settings})
    return shop, settings


SYNC_EVERY = 20


def _sync_cod_orders(shop: str) -> None:
    """Encuentra pedidos de "Paga al recibir con CoDi" (por si el webhook o la página de gracias no corrió)."""
    now = int(time.time())
    last = db.get(f"SYNCCOD#{shop}", "META") or {}
    if now - int(last.get("at") or 0) < SYNC_EVERY:
        return
    db.put({"pk": f"SYNCCOD#{shop}", "sk": "META", "at": now, "ttl": now + 86400})
    try:
        for order in shopify.recent_pending_orders(shop):
            if payments.is_cod_gateway(order.get("paymentGatewayNames")) and \
                    not payments.get_payment(shop, payments.KIND_ORDER, order["id"]):
                payments.ensure_order_payment(shop, order["id"])
    except Exception:  # noqa: BLE001 - el panel sigue funcionando aunque falle la sincronización
        log.exception("No se pudieron sincronizar los pedidos de pago al recibir de %s", shop)


def _overview(shop: str, settings: dict) -> dict:
    base = config.public_base_url()
    _sync_cod_orders(shop)
    has_shop_key = bool(settings.get("pey_api_key"))
    api_key, webhook_secret = payments.pey_credentials(shop)
    return {
        "shop": shop,
        "stats": payments.stats(shop),
        "payments": payments.recent_payments(shop, 30),
        "groups": groups.recent(shop),
        "settings": {
            **{k: settings.get(k, "") for k in EDITABLE - SECRET_FIELDS},
            "pey_api_key": _mask(settings.get("pey_api_key", "")),
            "pey_webhook_secret": _mask(settings.get("pey_webhook_secret", "")),
        },
        "setup": {
            "pey_api_key": bool(api_key),
            "pey_key_source": "tienda" if has_shop_key else ("global" if api_key else "ninguna"),
            "pey_webhook_secret": bool(webhook_secret),
            "whatsapp": whatsapp.is_configured() and config.secret("default_shop") == shop,
            "whatsapp_provider": whatsapp.provider(),
        },
        "urls": {
            "base": base,
            "super_store": f"{config.share_base_url()}/t/{settings.get('slug') or shop.removesuffix('.myshopify.com')}",
            "pey_webhook": payments.pey_webhook_url(shop),
            "whatsapp_webhook": f"{base}/webhooks/whatsapp",
            "twilio_webhook": f"{base}/webhooks/twilio",
            "mcp": f"{base}/mcp/{shop}",
            "directory_mcp": f"{base}/mcp",
            "chat": f"{base}/chat/{shop.removesuffix('.myshopify.com')}",
            "live": f"{base}/live/{shop}?t={settings.get('live_token', '')}",
        },
    }


def _save_settings(shop: str, settings: dict, body: dict) -> dict:
    for key, value in body.items():
        if key not in EDITABLE:
            continue
        value = str(value if value is not None else "").strip()
        if key == "kind" and value != "cafe":
            value = ""  # súper o tiendita, el valor por defecto
        if key == "slug":
            value = directory.claim_slug(shop, value, settings.get("slug", ""))
        if key in SECRET_FIELDS and (not value or value.startswith("••••")):
            continue  # no se cambió
        if key in MONEY_FIELDS and value:
            try:
                value = str(Decimal(value).quantize(Decimal("0.01")))
            except InvalidOperation as exc:
                raise HttpError(400, f"{key} debe ser un número", "invalid_number") from exc
        settings[key] = value[:2000]
    db.update(f"SHOP#{shop}", "META", {"settings": settings})
    db.delete("DIRCACHE", "META")  # el directorio de tiendas muestra el nombre y la descripción nuevos
    return settings


def _live_auth(event) -> str:
    shop = shopify.valid_shop((event.get("pathParameters") or {}).get("shop", ""))
    token = http.query(event).get("t", "")
    item = shopify.get_shop(shop) or {}
    expected = (item.get("settings") or {}).get("live_token", "")
    if not expected or not hmac.compare_digest(token, expected):
        raise HttpError(403, "Enlace no válido", "forbidden")
    return shop


def _live_data(shop: str) -> dict:
    item = shopify.get_shop(shop) or {}
    settings = item.get("settings") or {}
    recent = []
    for p in payments.recent_payments(shop, 12):
        recent.append({k: p.get(k) for k in ("name", "channel", "status", "amount", "items", "paid_at", "created_at", "seconds_to_pay")})
    return {
        "shop_name": settings.get("display_name") or shop.split(".")[0].replace("-", " ").title(),
        "stats": payments.stats(shop),
        "payments": recent,
    }


@http.safe
def handler(event, context):
    path = http.path(event)
    method = http.method(event)

    if path == "/app":
        ancestors = "https://admin.shopify.com"
        try:
            ancestors = f"https://{shopify.valid_shop(http.query(event).get('shop', ''))} {ancestors}"
        except HttpError:
            pass
        return http.html(
            web.admin_page(config.secret("shopify_api_key")),
            extra_headers={"content-security-policy": f"frame-ancestors {ancestors};"},
        )

    if path == "/":
        return http.html(casa_pages.directory_page())

    if path == "/privacy":
        return http.html(web.privacy_page())

    if path.startswith("/live/"):
        _live_auth(event)
        return http.html(web.live_page())

    if path.startswith("/api/live/"):
        return http.respond(200, _live_data(_live_auth(event)))

    shop, settings = _authed_shop(event)
    route = path.rsplit("/", 1)[-1]

    if route == "overview" and method == "GET":
        return http.respond(200, _overview(shop, settings))

    if route == "settings" and method == "POST":
        _save_settings(shop, settings, http.json_body(event))
        return http.respond(200, _overview(shop, settings))

    if route == "test-pey" and method == "POST":
        api_key, _ = payments.pey_credentials(shop)
        try:
            qr = pey.create_qr(api_key, 0, "Prueba de conexión", metadata={"shop": shop, "kind": "test"}, expiration=360)
        except pey.PeyError as exc:
            return http.respond(200, {"ok": False, "error": f"{exc.error_type}: {exc.message}"})
        return http.respond(200, {"ok": True, "qr_id": qr.get("id")})

    raise HttpError(404, "Ruta no encontrada", "not_found")
