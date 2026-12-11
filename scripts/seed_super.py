#!/usr/bin/env python3
"""Catálogo de supermercado para la demo de la lista del súper: todo a $0.01 para probar con CoDi real.

Uso:  scripts/seed_super.py [--shop=x.myshopify.com]
  Crea o actualiza los productos de súper y pasa a BORRADOR todos los demás productos activos de la tienda
  (no borra nada: se pueden reactivar desde Shopify Admin).

Requiere TABLE_NAME y SECRET_ARN en el entorno y el permiso write_products.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app import config, shopify  # noqa: E402

PRICE = "0.01"
VENDOR = "Súper de la colonia"

# El catálogo vive en catalogo_super.json: productos genéricos de súper y de tiendita, por pasillo.
# Fotos con licencia libre de Wikimedia Commons; el crédito va en la descripción como pide la licencia.
PRODUCTS = json.loads((Path(__file__).resolve().parent / "catalogo_super.json").read_text(encoding="utf-8"))

FIND = """query($q: String!) { products(first: 1, query: $q) { nodes { id status media(first: 1) { nodes { id } } } } }"""
ACTIVE = """query($after: String) { products(first: 100, after: $after, query: "status:active") {
  nodes { id handle title } pageInfo { hasNextPage endCursor } } }"""
SET = """mutation($input: ProductSetInput!) {
  productSet(synchronous: true, input: $input) { product { id title } userErrors { field message } }
}"""
UPDATE = """mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { product { id status } userErrors { message } } }"""


def product_input(p: dict, existing: dict | None) -> dict:
    data = {
        "handle": p["handle"],
        "title": p["title"],
        "descriptionHtml": f"<p>{p['description']}</p><p><small>Foto ilustrativa: {p['credit']}</small></p>",
        "vendor": VENDOR,
        "productType": p["type"],
        "tags": p["tags"] + ["súper"],
        "status": "ACTIVE",
        "productOptions": [{"name": "Title", "values": [{"name": "Default Title"}]}],
        "variants": [{
            "optionValues": [{"optionName": "Title", "name": "Default Title"}],
            "price": PRICE,
            "sku": p["handle"].upper()[:30],
            "inventoryPolicy": "CONTINUE",
            "inventoryItem": {"tracked": False, "requiresShipping": True},
        }],
    }
    if existing:
        data["id"] = existing["id"]
    if not (existing and existing["media"]["nodes"]):
        data["files"] = [{"originalSource": p["image"], "contentType": "IMAGE", "alt": p["title"]}]
    return data


def main() -> None:
    shop = shopify.valid_shop(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--shop=")), "")
                              or config.secret("default_shop"))
    print(f"Tienda: {shop}")
    handles = {p["handle"] for p in PRODUCTS}
    for p in PRODUCTS:
        found = shopify.graphql(shop, FIND, {"q": f"handle:{p['handle']}"})["products"]["nodes"]
        existing = found[0] if found else None
        res = shopify.graphql(shop, SET, {"input": product_input(p, existing)})["productSet"]
        print(f"  ✗ {p['title']}: {res['userErrors']}" if res["userErrors"]
              else f"  {'↻' if existing else '✓'} {p['title']}  ${PRICE}")

    after = None
    while True:
        page = shopify.graphql(shop, ACTIVE, {"after": after})["products"]
        for node in page["nodes"]:
            if node["handle"] not in handles:
                res = shopify.graphql(shop, UPDATE, {"p": {"id": node["id"], "status": "DRAFT"}})["productUpdate"]
                print(f"  ⤵ borrador: {node['title']}" + (f"  {res['userErrors']}" if res["userErrors"] else ""))
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]


if __name__ == "__main__":
    main()
