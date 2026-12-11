#!/usr/bin/env python3
"""Catálogo de supermercado para la demo del pedido en grupo: todo a $0.01 para probar con CoDi real.

Uso:  scripts/seed_super.py [--shop=x.myshopify.com]
  Crea o actualiza los productos de súper y pasa a BORRADOR todos los demás productos activos de la tienda
  (no borra nada: se pueden reactivar desde Shopify Admin).

Requiere TABLE_NAME y SECRET_ARN en el entorno y el permiso write_products.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app import config, shopify  # noqa: E402

PRICE = "0.01"
VENDOR = "Súper de la colonia"

# Fotos con licencia libre de Wikimedia Commons; el crédito va en la descripción como pide la licencia.
PRODUCTS = [
    {
        "handle": "leche-entera-1l",
        "title": "Leche entera · 1 L",
        "type": "Lácteos",
        "tags": [
            "leche",
            "lácteos",
            "desayuno"
        ],
        "description": "Leche entera pasteurizada y homogeneizada. Para el café, el cereal y el licuado de la mañana.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/30/Glass_milk_bottle_cardboard_cap_and_opener.jpg/1280px-Glass_milk_bottle_cardboard_cap_and_opener.jpg",
        "credit": "Bruce C. Cooper / Wikimedia Commons / CC BY-SA 4.0"
    },
    {
        "handle": "huevo-blanco-12",
        "title": "Huevo · 12 piezas",
        "type": "Huevo",
        "tags": [
            "huevo",
            "desayuno",
            "proteína"
        ],
        "description": "Docena de huevo fresco de gallina. Para los chilaquiles, el huevo a la mexicana o el pastel.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/83/Egg_cartons_with_chicken_eggs_03.jpg/1280px-Egg_cartons_with_chicken_eggs_03.jpg",
        "credit": "Krzysztof Golik / Wikimedia Commons / CC BY-SA 4.0"
    },
    {
        "handle": "tortillas-maiz-1kg",
        "title": "Tortillas de maíz · 1 kg",
        "type": "Tortillería",
        "tags": [
            "tortillas",
            "maíz",
            "comida"
        ],
        "description": "Tortillas de maíz nixtamalizado, hechas el mismo día. Para tacos, enchiladas y totopos.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/bf/Stacks_of_corn_tortillas_and_flour_tortillas%2C_top_view.jpg/1280px-Stacks_of_corn_tortillas_and_flour_tortillas%2C_top_view.jpg",
        "credit": "Vigilantcosmicpenguin / Wikimedia Commons / CC BY 4.0"
    },
    {
        "handle": "frijol-negro-1kg",
        "title": "Frijol negro · 1 kg",
        "type": "Abarrotes",
        "tags": [
            "frijol",
            "abarrotes",
            "despensa"
        ],
        "description": "Frijol negro seleccionado, de cocción pareja. Para frijoles de olla, refritos o enfrijoladas.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b4/Black_Beans_2.JPG/1280px-Black_Beans_2.JPG",
        "credit": "Wilfredo Rodríguez (Wilfredor) / Wikimedia Commons / CC BY-SA 3.0"
    },
    {
        "handle": "arroz-blanco-1kg",
        "title": "Arroz blanco · 1 kg",
        "type": "Abarrotes",
        "tags": [
            "arroz",
            "abarrotes",
            "despensa"
        ],
        "description": "Arroz grano largo para arroz rojo, blanco o a la mexicana. Rinde para toda la semana.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c7/Raw_White_Rice.jpg/1280px-Raw_White_Rice.jpg",
        "credit": "Uthman salma / Wikimedia Commons / CC0"
    },
    {
        "handle": "azucar-estandar-1kg",
        "title": "Azúcar estándar · 1 kg",
        "type": "Abarrotes",
        "tags": [
            "azúcar",
            "abarrotes",
            "despensa"
        ],
        "description": "Azúcar de caña para endulzar el café, el agua fresca y la repostería.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/31/Sugar_on_a_blue_plate_%28close_up%29.jpg/1280px-Sugar_on_a_blue_plate_%28close_up%29.jpg",
        "credit": "User:Lcarsdata / Wikimedia Commons / CC BY-SA 3.0"
    },
    {
        "handle": "cafe-molido-400g",
        "title": "Café molido · 400 g",
        "type": "Abarrotes",
        "tags": [
            "café",
            "desayuno",
            "oficina"
        ],
        "description": "Café 100% arábica de tueste medio, molido para cafetera de goteo o de olla. El de la oficina.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ee/Coffee_powdered.jpg/1280px-Coffee_powdered.jpg",
        "credit": "Kulmalukko / Wikimedia Commons / CC BY-SA 3.0"
    },
    {
        "handle": "galletas-maria",
        "title": "Galletas María · paquete",
        "type": "Abarrotes",
        "tags": [
            "galletas",
            "botana",
            "oficina"
        ],
        "description": "Galletas María clásicas. Para el café, la lonchera o el antojo de media tarde.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/87/Galleta_Mar%C3%ADa.jpg/1280px-Galleta_Mar%C3%ADa.jpg",
        "credit": "Diádoco, Bucephala / Wikimedia Commons / CC BY-SA 3.0"
    },
    {
        "handle": "aguacate-hass-1kg",
        "title": "Aguacate Hass · 1 kg",
        "type": "Frutas y verduras",
        "tags": [
            "aguacate",
            "verdura",
            "guacamole"
        ],
        "description": "Aguacate Hass de Michoacán, en su punto. Para el guacamole, las tortas y los tacos.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c9/Avocado_Hass_-_single_and_halved.jpg/1280px-Avocado_Hass_-_single_and_halved.jpg",
        "credit": "Ivar Leidus / Wikimedia Commons / CC BY-SA 4.0"
    },
    {
        "handle": "jitomate-saladet-1kg",
        "title": "Jitomate saladet · 1 kg",
        "type": "Frutas y verduras",
        "tags": [
            "jitomate",
            "verdura",
            "salsa"
        ],
        "description": "Jitomate saladet firme y rojo. Para la salsa, el arroz y la ensalada.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/70/Roma_tomatoes_%28509115549%29.jpg/1280px-Roma_tomatoes_%28509115549%29.jpg",
        "credit": "Simon Law from Montréal, QC, Canada / Wikimedia Commons / CC BY-SA 2.0"
    },
    {
        "handle": "limon-sin-semilla-1kg",
        "title": "Limón sin semilla · 1 kg",
        "type": "Frutas y verduras",
        "tags": [
            "limón",
            "fruta",
            "agua fresca"
        ],
        "description": "Limón persa jugoso y sin semilla. Para el agua, los tacos y todo lo demás.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e7/Lime_-_whole_and_halved.jpg/1280px-Lime_-_whole_and_halved.jpg",
        "credit": "Ivar Leidus / Wikimedia Commons / CC BY-SA 4.0"
    },
    {
        "handle": "platano-tabasco-1kg",
        "title": "Plátano Tabasco · 1 kg",
        "type": "Frutas y verduras",
        "tags": [
            "plátano",
            "fruta",
            "desayuno"
        ],
        "description": "Plátano Tabasco dulce, para el licuado, la avena o de colación.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a9/Bunch_of_bananas_on_sale.jpg/1280px-Bunch_of_bananas_on_sale.jpg",
        "credit": "Wilfredo Rodríguez (Wilfredor) / Wikimedia Commons / CC0"
    },
    {
        "handle": "manzana-roja-1kg",
        "title": "Manzana roja · 1 kg",
        "type": "Frutas y verduras",
        "tags": [
            "manzana",
            "fruta",
            "lonchera"
        ],
        "description": "Manzana roja crujiente y dulce. La colación de la lonchera.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/15/Red_Apple.jpg/1280px-Red_Apple.jpg",
        "credit": "Abhijit Tembhekar from Mumbai, India / Wikimedia Commons / CC BY 2.0"
    },
    {
        "handle": "pan-de-caja-grande",
        "title": "Pan de caja grande",
        "type": "Panadería",
        "tags": [
            "pan",
            "sándwich",
            "desayuno"
        ],
        "description": "Pan blanco de caja, rebanado. Para los sándwiches de la semana.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/77/Tin_Loaf_-_one_slash_in_the_crust.jpg/1280px-Tin_Loaf_-_one_slash_in_the_crust.jpg",
        "credit": "Mike Finn / Wikimedia Commons / CC BY 2.0"
    },
    {
        "handle": "agua-natural-1-5l",
        "title": "Agua natural · 1.5 L",
        "type": "Bebidas",
        "tags": [
            "agua",
            "bebidas",
            "oficina"
        ],
        "description": "Agua purificada en botella de 1.5 litros.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/4/4b/Plastic_Water_Bottle.jpg",
        "credit": "Kykywinks / Wikimedia Commons / CC BY-SA 4.0"
    },
    {
        "handle": "papel-higienico-4-rollos",
        "title": "Papel higiénico · 4 rollos",
        "type": "Limpieza y hogar",
        "tags": [
            "papel",
            "hogar",
            "limpieza"
        ],
        "description": "Papel higiénico de doble hoja, suave y resistente. Paquete de 4 rollos.",
        "image": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/44/Toilet_Paper%21.jpg/1280px-Toilet_Paper%21.jpg",
        "credit": "amyshuff / Wikimedia Commons / CC BY 2.0"
    },
    {
        "handle": "detergente-polvo-1kg",
        "title": "Detergente en polvo · 1 kg",
        "type": "Limpieza y hogar",
        "tags": [
            "detergente",
            "limpieza",
            "ropa"
        ],
        "description": "Detergente en polvo para ropa blanca y de color. Para lavadora o a mano.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/9/94/Detergent_powder_with_laundry_enzymes.jpg",
        "credit": "Autor en Wikimedia Commons / Wikimedia Commons / CC BY-SA 4.0"
    }
]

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
