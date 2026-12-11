"""Cliente de Shopify: session tokens, token exchange, HMAC de webhooks y Admin GraphQL."""
import base64
import hashlib
import hmac
import json
import logging
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

import jwt

from . import config, db
from .http import HttpError

log = logging.getLogger()

API_VERSION = "2026-10"
SHOP_RE = re.compile(r"^[a-z0-9][a-z0-9-]*\.myshopify\.com$")


def valid_shop(shop: str) -> str:
    shop = (shop or "").strip().lower()
    if not SHOP_RE.match(shop):
        raise HttpError(400, "Tienda inválida", "invalid_shop")
    return shop


# --- Autenticación -------------------------------------------------------------

def verify_session_token(token: str) -> dict:
    """Valida un session token (App Bridge o extensión de checkout). Regresa los claims + 'shop'."""
    if not token:
        raise HttpError(401, "Falta el session token", "unauthorized")
    try:
        claims = jwt.decode(
            token,
            config.secret("shopify_api_secret"),
            algorithms=["HS256"],
            audience=config.secret("shopify_api_key"),
            leeway=10,
            options={"require": ["exp", "dest", "aud"]},
        )
    except jwt.PyJWTError as exc:
        raise HttpError(401, f"Session token inválido: {exc}", "unauthorized") from exc
    dest = claims.get("dest", "")
    shop = urlparse(dest).hostname if "://" in dest else dest
    claims["shop"] = valid_shop(shop)
    return claims


def verify_webhook_hmac(body: bytes, hmac_header: str) -> bool:
    digest = hmac.new(config.secret("shopify_api_secret").encode(), body, hashlib.sha256).digest()
    return hmac.compare_digest(base64.b64encode(digest).decode(), hmac_header or "")


def _post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 20) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, default=db.json_default).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        log.warning("POST %s -> %s %s", url, exc.code, raw[:500])
        err = HttpError(502, f"Shopify respondió {exc.code}", "shopify_error")
        err.upstream_status = exc.code
        raise err from exc


def exchange_token(shop: str, session_token: str) -> dict:
    """Token exchange: session token -> access token offline (instalación administrada por Shopify)."""
    data = _post_json(
        f"https://{shop}/admin/oauth/access_token",
        {
            "client_id": config.secret("shopify_api_key"),
            "client_secret": config.secret("shopify_api_secret"),
            "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
            "subject_token": session_token,
            "subject_token_type": "urn:ietf:params:oauth:token-type:id_token",
            "requested_token_type": "urn:shopify:params:oauth:token-type:offline-access-token",
            # Shopify ya no acepta tokens offline sin caducidad en el Admin API:
            # pedimos uno que expira y se renueva con refresh_token.
            "expiring": "1",
        },
    )
    now = int(time.time())
    item = {
        "pk": f"SHOP#{shop}",
        "sk": "META",
        "shop": shop,
        "access_token": data["access_token"],
        "scope": data.get("scope", ""),
        "installed_at": now,
    }
    if data.get("expires_in"):
        item["access_token_expires_at"] = now + int(data["expires_in"]) - 60
    if data.get("refresh_token"):
        item["refresh_token"] = data["refresh_token"]
    existing = db.get(f"SHOP#{shop}", "META") or {}
    item["settings"] = existing.get("settings", {})
    for key in ("shop_name",):
        if existing.get(key):
            item[key] = existing[key]
    db.put(item)
    db.put({"pk": "DIRECTORY", "sk": shop, "shop": shop, "registered_at": now})
    return item


def _refresh(shop_item: dict) -> str:
    data = _post_json(
        f"https://{shop_item['shop']}/admin/oauth/access_token",
        {
            "client_id": config.secret("shopify_api_key"),
            "client_secret": config.secret("shopify_api_secret"),
            "grant_type": "refresh_token",
            "refresh_token": shop_item["refresh_token"],
        },
    )
    values = {"access_token": data["access_token"]}
    if data.get("expires_in"):
        values["access_token_expires_at"] = int(time.time()) + int(data["expires_in"]) - 60
    if data.get("refresh_token"):
        values["refresh_token"] = data["refresh_token"]
    db.update(f"SHOP#{shop_item['shop']}", "META", values)
    return data["access_token"]


def get_shop(shop: str) -> dict | None:
    return db.get(f"SHOP#{shop}", "META")


def access_token(shop: str) -> str:
    item = get_shop(shop)
    if not item or not item.get("access_token"):
        raise HttpError(409, f"La app no está instalada en {shop}", "not_installed")
    exp = item.get("access_token_expires_at")
    if exp and int(exp) < time.time() and item.get("refresh_token"):
        return _refresh(item)
    return item["access_token"]


# Si la app pide permisos nuevos, el token guardado no los tiene: se hace token exchange otra vez.
REQUIRED_SCOPES = {"write_products", "write_orders", "write_draft_orders", "write_merchant_managed_fulfillment_orders"}


def ensure_installed(shop: str, session_token: str) -> dict:
    """Garantiza un token válido. Si el guardado es antiguo (sin caducidad) o ya venció, se renueva."""
    item = get_shop(shop)
    granted = set((item or {}).get("scope", "").split(","))
    if item and item.get("access_token") and item.get("refresh_token") and REQUIRED_SCOPES <= granted:
        exp = item.get("access_token_expires_at")
        if not exp or int(exp) > time.time():
            return item
        try:
            _refresh(item)
            return get_shop(shop)
        except HttpError:
            log.warning("No se pudo renovar el token de %s; se hace token exchange", shop)
    return exchange_token(shop, session_token)


# --- Admin GraphQL -------------------------------------------------------------

class ShopifyGraphQLError(Exception):
    pass


def graphql(shop: str, query: str, variables: dict | None = None) -> dict:
    url = f"https://{shop}/admin/api/{API_VERSION}/graphql.json"
    payload = {"query": query, "variables": variables or {}}
    try:
        data = _post_json(url, payload, headers={"X-Shopify-Access-Token": access_token(shop)})
    except HttpError as err:
        # Token vencido o revocado: renovamos una vez y reintentamos.
        item = get_shop(shop) or {}
        if getattr(err, "upstream_status", 0) not in (401, 403) or not item.get("refresh_token"):
            raise
        data = _post_json(url, payload, headers={"X-Shopify-Access-Token": _refresh(item)})
    if data.get("errors"):
        raise ShopifyGraphQLError(json.dumps(data["errors"])[:800])
    return data["data"]


def numeric_id(gid: str) -> str:
    return str(gid).rsplit("/", 1)[-1]


def order_gid(ident: str) -> str:
    return ident if str(ident).startswith("gid://") else f"gid://shopify/Order/{ident}"


def draft_gid(ident: str) -> str:
    return ident if str(ident).startswith("gid://") else f"gid://shopify/DraftOrder/{ident}"


# --- Consultas de negocio ------------------------------------------------------

ORDER_QUERY = """
query Order($id: ID!) {
  order(id: $id) {
    id
    name
    createdAt
    displayFinancialStatus
    paymentGatewayNames
    totalOutstandingSet { shopMoney { amount currencyCode } }
    totalPriceSet { shopMoney { amount currencyCode } }
    displayFulfillmentStatus
    lineItems(first: 20) { nodes { title quantity } }
  }
}
"""


def get_order(shop: str, gid: str) -> dict | None:
    return graphql(shop, ORDER_QUERY, {"id": order_gid(gid)}).get("order")


MARK_PAID = """
mutation MarkPaid($input: OrderMarkAsPaidInput!) {
  orderMarkAsPaid(input: $input) {
    order { id name displayFinancialStatus }
    userErrors { field message }
  }
}
"""


def mark_order_paid(shop: str, gid: str) -> dict:
    data = graphql(shop, MARK_PAID, {"input": {"id": order_gid(gid)}})["orderMarkAsPaid"]
    errors = data.get("userErrors") or []
    if errors:
        # Si ya estaba pagado no es error para nosotros.
        order = get_order(shop, gid) or {}
        if order.get("displayFinancialStatus") == "PAID":
            return order
        raise ShopifyGraphQLError(json.dumps(errors))
    return data["order"]


RECENT_PENDING = """
query Recent($q: String!) {
  orders(first: 30, sortKey: CREATED_AT, reverse: true, query: $q) {
    nodes { id name paymentGatewayNames displayFinancialStatus }
  }
}
"""


def recent_pending_orders(shop: str) -> list[dict]:
    """Pedidos recientes sin pagar (para encontrar los de pago al recibir)."""
    return graphql(shop, RECENT_PENDING, {"q": "financial_status:pending OR financial_status:partially_paid"})["orders"]["nodes"]


FULFILLMENT_ORDERS = """
query FO($id: ID!) { order(id: $id) { fulfillmentOrders(first: 10) { nodes { id status } } } }
"""

FULFILL = """
mutation Fulfill($f: FulfillmentInput!) {
  fulfillmentCreate(fulfillment: $f) { fulfillment { id status } userErrors { field message } }
}
"""

DELIVERED = """
mutation Delivered($e: FulfillmentEventInput!) {
  fulfillmentEventCreate(fulfillmentEvent: $e) { fulfillmentEvent { id status } userErrors { field message } }
}
"""

TAGS_ADD = """
mutation Tags($id: ID!, $tags: [String!]!) { tagsAdd(id: $id, tags: $tags) { userErrors { message } } }
"""


def add_tags(shop: str, gid: str, tags: list[str]) -> None:
    graphql(shop, TAGS_ADD, {"id": order_gid(gid), "tags": tags})


def fulfill_order(shop: str, gid: str) -> str | None:
    """Marca el pedido como enviado y entregado (lo entregó el repartidor en la puerta)."""
    nodes = graphql(shop, FULFILLMENT_ORDERS, {"id": order_gid(gid)})["order"]["fulfillmentOrders"]["nodes"]
    open_ids = [n["id"] for n in nodes if n["status"] in ("OPEN", "IN_PROGRESS", "SCHEDULED")]
    if not open_ids:
        return None  # ya estaba preparado
    data = graphql(shop, FULFILL, {"f": {
        "lineItemsByFulfillmentOrder": [{"fulfillmentOrderId": i} for i in open_ids],
        "notifyCustomer": False,
    }})["fulfillmentCreate"]
    if data.get("userErrors"):
        raise ShopifyGraphQLError(json.dumps(data["userErrors"]))
    fid = data["fulfillment"]["id"]
    try:
        graphql(shop, DELIVERED, {"e": {"fulfillmentId": fid, "status": "DELIVERED",
                                        "message": "Entregado en la puerta, pagado con CoDi"}})
    except Exception:  # noqa: BLE001 - el estado "entregado" es un extra
        log.warning("No se pudo registrar el evento de entrega de %s", gid)
    return fid


SHOP_INFO = """
query { shop { name currencyCode myshopifyDomain primaryDomain { url } } }
"""


def shop_info(shop: str) -> dict:
    return graphql(shop, SHOP_INFO)["shop"]


PRODUCTS_QUERY = """
query Products($q: String, $first: Int!) {
  products(first: $first, query: $q, sortKey: RELEVANCE) {
    nodes {
      id
      title
      description(truncateAt: 280)
      productType
      tags
      onlineStoreUrl
      featuredMedia { preview { image { url } } }
      variants(first: 10) {
        nodes { id title price availableForSale inventoryQuantity }
      }
    }
  }
}
"""

PRODUCTS_ALL_QUERY = PRODUCTS_QUERY.replace("sortKey: RELEVANCE", "sortKey: TITLE")


def search_products(shop: str, text: str, first: int = 8, fallback: bool = True) -> list[dict]:
    q = (text or "").strip()
    query = PRODUCTS_QUERY if q else PRODUCTS_ALL_QUERY
    variables = {"first": first, "q": f"status:active AND ({q})" if q else "status:active"}
    nodes = graphql(shop, query, variables)["products"]["nodes"]
    if not nodes and q and fallback:
        # Búsqueda laxa: sin coincidencia exacta, devuelve el catálogo para que el agente elija.
        nodes = graphql(shop, PRODUCTS_ALL_QUERY, {"first": 25, "q": "status:active"})["products"]["nodes"]
    out = []
    for p in nodes:
        out.append({
            "product_id": p["id"],
            "title": p["title"],
            "description": p.get("description") or "",
            "type": p.get("productType") or "",
            "tags": p.get("tags") or [],
            "url": p.get("onlineStoreUrl"),
            "image": (((p.get("featuredMedia") or {}).get("preview") or {}).get("image") or {}).get("url"),
            "variants": [
                {
                    "variant_id": v["id"],
                    "title": v["title"],
                    "price": v["price"],
                    "available": bool(v.get("availableForSale")),
                    "inventory": v.get("inventoryQuantity"),
                }
                for v in p["variants"]["nodes"]
            ],
        })
    return out


CATALOG_QUERY = """
query Catalog($first: Int!, $after: String) {
  products(first: $first, after: $after, query: "status:active", sortKey: TITLE) {
    nodes {
      id
      title
      description(truncateAt: 200)
      productType
      featuredMedia { preview { image { url(transform: {maxWidth: 480, maxHeight: 480}) } } }
      variants(first: 5) { nodes { id title price availableForSale } }
    }
    pageInfo { hasNextPage endCursor }
  }
}
"""


def all_products(shop: str, limit: int = 300) -> list[dict]:
    """Catálogo activo completo, por páginas (una tienda de abarrotes pasa fácil de 100 productos)."""
    out, after = [], None
    while len(out) < limit:
        try:
            page = graphql(shop, CATALOG_QUERY, {"first": 50, "after": after})["products"]
        except Exception:  # noqa: BLE001 - si una página falla (p. ej. límite de la API), se sirve lo ya leído
            if not out:
                raise
            log.exception("Catálogo de %s incompleto: falló una página", shop)
            break
        for p in page["nodes"]:
            out.append({
                "product_id": p["id"],
                "title": p["title"],
                "description": p.get("description") or "",
                "type": p.get("productType") or "",
                "image": (((p.get("featuredMedia") or {}).get("preview") or {}).get("image") or {}).get("url"),
                "variants": [{"variant_id": v["id"], "title": v["title"], "price": v["price"],
                              "available": bool(v.get("availableForSale"))} for v in p["variants"]["nodes"]],
            })
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    return out[:limit]


DRAFT_CREATE = """
mutation DraftCreate($input: DraftOrderInput!) {
  draftOrderCreate(input: $input) {
    draftOrder {
      id
      name
      subtotalPriceSet { shopMoney { amount currencyCode } }
      totalShippingPriceSet { shopMoney { amount currencyCode } }
      totalPriceSet { shopMoney { amount currencyCode } }
      lineItems(first: 20) { nodes { title variantTitle quantity originalUnitPriceSet { shopMoney { amount } } } }
    }
    userErrors { field message }
  }
}
"""


def create_draft_order(shop: str, draft_input: dict) -> dict:
    data = graphql(shop, DRAFT_CREATE, {"input": draft_input})["draftOrderCreate"]
    if data.get("userErrors"):
        raise ShopifyGraphQLError(json.dumps(data["userErrors"], ensure_ascii=False))
    return data["draftOrder"]


DRAFT_DELETE = """
mutation DraftDelete($input: DraftOrderDeleteInput!) {
  draftOrderDelete(input: $input) { deletedId userErrors { field message } }
}
"""


def delete_draft_order(shop: str, gid: str) -> None:
    try:
        graphql(shop, DRAFT_DELETE, {"input": {"id": draft_gid(gid)}})
    except Exception:  # noqa: BLE001 - limpieza best-effort
        log.warning("No se pudo borrar el borrador %s", gid)


DRAFT_COMPLETE = """
mutation DraftComplete($id: ID!) {
  draftOrderComplete(id: $id) {
    draftOrder { id status order { id name } }
    userErrors { field message }
  }
}
"""

DRAFT_QUERY = """
query Draft($id: ID!) { draftOrder(id: $id) { id status order { id name } } }
"""


def complete_draft_order(shop: str, gid: str) -> dict:
    """Convierte el borrador en pedido PAGADO (paymentPending=false por omisión)."""
    data = graphql(shop, DRAFT_COMPLETE, {"id": draft_gid(gid)})["draftOrderComplete"]
    if data.get("userErrors"):
        current = graphql(shop, DRAFT_QUERY, {"id": draft_gid(gid)}).get("draftOrder") or {}
        if current.get("status") == "COMPLETED" and current.get("order"):
            return current["order"]
        raise ShopifyGraphQLError(json.dumps(data["userErrors"], ensure_ascii=False))
    return data["draftOrder"]["order"]
