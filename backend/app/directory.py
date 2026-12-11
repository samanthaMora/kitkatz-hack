"""Directorio Cobrito: tiendas Shopify que aceptan compras de asistentes de IA y cobran con CoDi.

Cada tienda que instala Cobrito queda en el índice (pk=DIRECTORY). Un asistente conectado al MCP del
directorio puede buscar en todas a la vez y armar un carrito con productos de varias tiendas; cada tienda
cobra su parte con CoDi directo a su propia cuenta.
"""
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor

from boto3.dynamodb.conditions import Key

from . import db, payments, shopify
from .http import HttpError

log = logging.getLogger()
PK = "DIRECTORY"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,22}[a-z0-9]$")
RESERVED_SLUGS = {"app", "api", "super", "privacy", "live", "grupo", "tienda", "tiendas", "cobrito", "admin", "webhooks"}


def register(shop: str) -> None:
    db.put({"pk": PK, "sk": shop, "shop": shop, "registered_at": int(time.time())})


def shop_name(shop: str, item: dict | None = None) -> str:
    item = item if item is not None else (shopify.get_shop(shop) or {})
    name = ((item.get("settings") or {}).get("display_name") or item.get("shop_name") or "").strip()
    if name:
        return name
    try:
        name = shopify.shop_info(shop).get("name") or ""
        if name and item.get("pk"):
            db.update(item["pk"], item["sk"], {"shop_name": name})
    except Exception:  # noqa: BLE001
        log.warning("No se pudo leer el nombre de %s", shop)
    return name or shop.split(".")[0]


def kind(shop: str, item: dict | None = None) -> str:
    """Qué vende la tienda: "super" (por defecto) o "cafe". Solo cambia los textos que ve la gente."""
    item = item if item is not None else (shopify.get_shop(shop) or {})
    return "cafe" if (item.get("settings") or {}).get("kind") == "cafe" else "super"


def resolve(value: str) -> str:
    """Lo que viene en el link de una tienda: su nombre corto o su dominio de Shopify (con o sin .myshopify.com)."""
    value = str(value or "").strip().lower()
    if SLUG_RE.match(value):
        hit = db.get(f"SLUG#{value}", "META")
        if hit:
            return hit["shop"]
    if value and "." not in value:
        value += ".myshopify.com"
    return value


def claim_slug(shop: str, slug: str, current: str = "") -> str:
    """Aparta un nombre corto para el link de la tienda (/t/<nombre>). Vacío lo libera."""
    slug = str(slug or "").strip().lower()
    if slug == (current or ""):
        return slug
    if slug:
        if not SLUG_RE.match(slug) or slug in RESERVED_SLUGS:
            raise HttpError(400, "El nombre corto lleva de 3 a 24 letras minúsculas, números o guiones", "invalid_slug")
        taken = db.get(f"SHOP#{slug}.myshopify.com", "META")
        if taken and f"{slug}.myshopify.com" != shop:
            raise HttpError(409, "Ese nombre corto ya lo usa otra tienda", "slug_taken")
        if not db.put({"pk": f"SLUG#{slug}", "sk": "META", "shop": shop, "created_at": int(time.time())},
                      condition="attribute_not_exists(pk)"):
            owner = db.get(f"SLUG#{slug}", "META") or {}
            if owner.get("shop") != shop:
                raise HttpError(409, "Ese nombre corto ya lo usa otra tienda", "slug_taken")
    if current:
        old = db.get(f"SLUG#{current}", "META") or {}
        if old.get("shop") == shop:
            db.delete(f"SLUG#{current}", "META")
    return slug


def listed_shops() -> list[dict]:
    """Tiendas activas, con CoDi configurado y que no se excluyeron del directorio."""
    resp = db.table().query(KeyConditionExpression=Key("pk").eq(PK))
    out = []
    for entry in resp.get("Items", []):
        shop = entry["sk"]
        item = shopify.get_shop(shop)
        if not item or item.get("uninstalled") or not item.get("access_token"):
            continue
        settings = item.get("settings") or {}
        if str(settings.get("directory", "")).lower() in ("no", "0", "false"):
            continue
        if not payments.pey_credentials(shop)[0]:
            continue
        out.append({
            "tienda": shop,
            "nombre": shop_name(shop, item),
            "descripcion": settings.get("directory_description", ""),
            "slug": settings.get("slug", ""),
            "tipo": kind(shop, item),
        })
    return out


def search(query: str, per_shop: int = 5) -> list[dict]:
    """Busca en todas las tiendas del directorio en paralelo. Solo regresa tiendas con coincidencias."""
    shops = listed_shops()

    def one(entry):
        try:
            found = shopify.search_products(entry["tienda"], query, first=per_shop, fallback=False)
        except Exception:  # noqa: BLE001 - una tienda caída no tumba la búsqueda
            log.exception("Búsqueda fallida en %s", entry["tienda"])
            return None
        found = [p for p in found if any(v["available"] for v in p["variants"])]
        return {**entry, "productos": found} if found else None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(one, shops))
    return [r for r in results if r]
