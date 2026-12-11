#!/usr/bin/env python3
"""Crea el catálogo de demostración (productos mexicanos) en la tienda de Shopify.

Uso:  scripts/seed_products.py [--shop=x.myshopify.com] [--group=despensa|artesania] [--hide-samples]
  --shop          tienda destino (por omisión, la tienda de la demo).
  --group         solo ese grupo de productos; los del otro grupo pasan a borrador en esa tienda.
                  Así la demo tiene dos tiendas distintas: una de despensa y otra de artesanías.
  --hide-samples  pasa a borrador los productos de ejemplo de Shopify (snowboards, cera de esquí).

Es idempotente: si un producto con el mismo handle ya existe, lo actualiza en vez de duplicarlo.
Requiere TABLE_NAME y SECRET_ARN (lo hace el wrapper scripts/with_env.sh) y el permiso write_products.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app import config, shopify  # noqa: E402

VENDOR = "Hecho en México"

PRODUCTS = [
    {
        "handle": "cafe-chiapas-altura-500g",
        "group": "despensa",
        "title": "Café de Chiapas de altura · 500 g",
        "type": "Café",
        "tags": ["café", "chiapas", "orgánico", "regalo", "desayuno"],
        "price": "249.00",
        "description": "Café 100% arábica cultivado a más de 1,200 m en la Sierra de Chiapas por pequeños productores. "
                       "Tueste medio, notas de chocolate y nuez. Grano entero o molido (indícalo en tu pedido).",
    },
    {
        "handle": "jarro-barro-oaxaca",
        "group": "despensa",
        "title": "Jarro de barro de Oaxaca",
        "type": "Cocina",
        "tags": ["barro", "oaxaca", "artesanía", "cocina", "regalo", "café de olla"],
        "price": "189.00",
        "description": "Jarro de barro hecho a mano en Oaxaca, ideal para café de olla o chocolate caliente. "
                       "Capacidad aproximada de 350 ml. Cada pieza es única.",
    },
    {
        "handle": "chocolate-mesa-oaxaca-500g",
        "group": "despensa",
        "title": "Chocolate de mesa oaxaqueño · 500 g",
        "type": "Despensa",
        "tags": ["chocolate", "oaxaca", "cacao", "despensa", "regalo"],
        "price": "160.00",
        "description": "Chocolate de metate con cacao, azúcar, canela y almendra, molido en Oaxaca. "
                       "Para chocolate caliente espumoso o para cocinar mole. 8 tablillas.",
    },
    {
        "handle": "salsa-macha-artesanal",
        "group": "despensa",
        "title": "Salsa macha artesanal · 250 ml",
        "type": "Despensa",
        "tags": ["salsa", "picante", "chile", "despensa", "veracruz"],
        "price": "120.00",
        "description": "Salsa macha estilo Veracruz con chile seco, ajo, cacahuate y ajonjolí en aceite. "
                       "Picor medio. Va con todo: tacos, huevos, pizza y hasta helado.",
    },
    {
        "handle": "alebrije-tallado-mano",
        "group": "artesania",
        "title": "Alebrije tallado a mano · mediano",
        "type": "Artesanía",
        "tags": ["alebrije", "oaxaca", "artesanía", "decoración", "regalo"],
        "price": "450.00",
        "description": "Alebrije de madera de copal tallado y pintado a mano en San Martín Tilcajete, Oaxaca. "
                       "Aprox. 15 cm. El animal y los colores varían: cada pieza es única.",
    },
    {
        "handle": "vainilla-papantla-3-vainas",
        "group": "despensa",
        "title": "Vainilla de Papantla · 3 vainas",
        "type": "Despensa",
        "tags": ["vainilla", "veracruz", "repostería", "despensa", "regalo"],
        "price": "150.00",
        "description": "Vainas de vainilla curadas de Papantla, Veracruz, cuna de la vainilla. "
                       "Aroma intenso para repostería, bebidas y postres.",
    },
    {
        "handle": "rebozo-algodon-tenancingo",
        "group": "artesania",
        "title": "Rebozo de algodón de Tenancingo",
        "type": "Textil",
        "tags": ["rebozo", "textil", "artesanía", "regalo", "moda"],
        "price": "890.00",
        "description": "Rebozo tejido en telar de pedal en Tenancingo, Estado de México, con flecos anudados a mano. "
                       "Algodón suave, aprox. 1.80 m. Colores surtidos.",
    },
    {
        "handle": "bolsa-palma-tejida",
        "group": "artesania",
        "title": "Bolsa de palma tejida",
        "type": "Accesorios",
        "tags": ["palma", "bolsa", "artesanía", "playa", "regalo"],
        "price": "320.00",
        "description": "Bolsa de palma natural tejida a mano en la Mixteca. Resistente y ligera, "
                       "perfecta para el mercado o la playa. Aprox. 35 × 30 cm.",
    },
    {
        "handle": "plato-talavera-puebla",
        "group": "artesania",
        "title": "Plato de talavera poblana · 25 cm",
        "type": "Cocina",
        "tags": ["talavera", "puebla", "cerámica", "decoración", "cocina", "regalo"],
        "price": "380.00",
        "description": "Plato de talavera auténtica de Puebla, pintado a mano con esmalte libre de plomo. "
                       "Sirve para decorar o para la mesa. 25 cm de diámetro.",
    },
]

# Fotos con licencia libre de Wikimedia Commons (URL, crédito que exige la licencia).
W = "https://upload.wikimedia.org/wikipedia/commons/thumb/"
IMAGES: dict[str, tuple[str, str, str]] = {
    "cafe-chiapas-altura-500g": (W + "f/f4/Caf%C3%A9_tostado_en_grano_.jpg/1280px-Caf%C3%A9_tostado_en_grano_.jpg",
                                 "Community Manager Cafiver", "CC BY-SA 4.0"),
    "jarro-barro-oaxaca": (W + "0/0a/Jarritos_de_barro_mexicanos.jpg/1280px-Jarritos_de_barro_mexicanos.jpg",
                           "Juan Carlos Fonseca Mata", "CC BY-SA 4.0"),
    "chocolate-mesa-oaxaca-500g": (W + "8/87/Tlacolula_Market_230122_31.jpg/1280px-Tlacolula_Market_230122_31.jpg",
                                   "Bluerasberry", "CC BY-SA 4.0"),
    "salsa-macha-artesanal": (W + "1/15/Salsa_macha.jpg/1280px-Salsa_macha.jpg", "BurseraLinanoe", "CC BY-SA 4.0"),
    "alebrije-tallado-mano": (W + "3/37/Alebrije_1_%28fcm%29.jpg/1280px-Alebrije_1_%28fcm%29.jpg",
                              "Frank C. Müller", "CC BY-SA 3.0"),
    "vainilla-papantla-3-vainas": (W + "0/06/Vanilla_6beans_%28rot._90_deg.%29.JPG/1280px-Vanilla_6beans_%28rot._90_deg.%29.JPG",
                                   "B.navez / Andrzej 22", "CC BY-SA 3.0"),
    "rebozo-algodon-tenancingo": (W + "0/03/Rebozos_de_Santa_Mar%C3%ADa.jpg/1280px-Rebozos_de_Santa_Mar%C3%ADa.jpg",
                                  "A01610095", "CC BY-SA 4.0"),
    "bolsa-palma-tejida": (W + "3/32/Tenates_de_palma.jpg/1280px-Tenates_de_palma.jpg", "Juanscott", "CC BY-SA 4.0"),
    "plato-talavera-puebla": (W + "0/03/TalaveraPlateMAPDF.JPG/1280px-TalaveraPlateMAPDF.JPG",
                              "AlejandroLinaresGarcia", "CC BY-SA 4.0"),
}

FIND = """query($q: String!) { products(first: 1, query: $q) { nodes { id title status media(first: 1) { nodes { id } } } } }"""

SET = """mutation($input: ProductSetInput!) {
  productSet(synchronous: true, input: $input) {
    product { id handle title status }
    userErrors { field message code }
  }
}"""

SAMPLES = """query { products(first: 50, query: "title:*Snowboard* OR title:*Ski*") { nodes { id title status } } }"""
UPDATE = """mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { product { id status } userErrors { message } } }"""


def description_html(p: dict) -> str:
    html = f"<p>{p['description']}</p>"
    if p["handle"] in IMAGES:
        _, author, lic = IMAGES[p["handle"]]
        html += f'<p><small>Foto ilustrativa: {author} / Wikimedia Commons / {lic}</small></p>'
    return html


def product_input(p: dict, existing: dict | None) -> dict:
    data = {
        "handle": p["handle"],
        "title": p["title"],
        "descriptionHtml": description_html(p),
        "vendor": VENDOR,
        "productType": p["type"],
        "tags": p["tags"],
        "status": "ACTIVE",
        "productOptions": [{"name": "Title", "values": [{"name": "Default Title"}]}],
        "variants": [{
            "optionValues": [{"optionName": "Title", "name": "Default Title"}],
            "price": p["price"],
            "sku": p["handle"].upper()[:30],
            "inventoryPolicy": "CONTINUE",
            "inventoryItem": {"tracked": False, "requiresShipping": True},
        }],
    }
    if existing:
        data["id"] = existing["id"]
    image = IMAGES.get(p["handle"])
    has_media = bool(existing and existing["media"]["nodes"])
    if image and not has_media:
        data["files"] = [{"originalSource": image[0], "contentType": "IMAGE", "alt": p["title"]}]
    return data


def _arg(name: str) -> str:
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{name}=")), "")


def main() -> None:
    shop = shopify.valid_shop(_arg("shop") or config.secret("default_shop"))
    group = _arg("group")
    print(f"Tienda: {shop}" + (f" · grupo: {group}" if group else ""))
    for p in PRODUCTS:
        if group and p["group"] != group:
            found = shopify.graphql(shop, FIND, {"q": f"handle:{p['handle']}"})["products"]["nodes"]
            if found and found[0]["status"] == "ACTIVE":
                shopify.graphql(shop, UPDATE, {"p": {"id": found[0]["id"], "status": "DRAFT"}})
                print(f"  ⤵ borrador (otro grupo): {p['title']}")
            continue
        found = shopify.graphql(shop, FIND, {"q": f"handle:{p['handle']}"})["products"]["nodes"]
        existing = found[0] if found else None
        res = shopify.graphql(shop, SET, {"input": product_input(p, existing)})["productSet"]
        if res["userErrors"]:
            print(f"  ✗ {p['title']}: {res['userErrors']}")
        else:
            print(f"  {'↻' if existing else '✓'} {res['product']['title']}  ${p['price']}")

    if "--hide-samples" in sys.argv:
        for node in shopify.graphql(shop, SAMPLES)["products"]["nodes"]:
            if node["status"] == "ACTIVE":
                res = shopify.graphql(shop, UPDATE, {"p": {"id": node["id"], "status": "DRAFT"}})["productUpdate"]
                print(f"  ⤵ borrador: {node['title']}" + (f"  {res['userErrors']}" if res["userErrors"] else ""))


if __name__ == "__main__":
    main()
