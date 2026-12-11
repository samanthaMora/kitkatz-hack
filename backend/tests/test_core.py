import base64
import hashlib
import hmac
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402

from app import agent, payments, pey, whatsapp  # noqa: E402
from app.handlers import mcp  # noqa: E402


def _sign(secret_b64: str, msg_id: str, ts: str, body: bytes) -> str:
    key = base64.b64decode(secret_b64)
    sig = base64.b64encode(hmac.new(key, f"{msg_id}.{ts}.".encode() + body, hashlib.sha256).digest()).decode()
    return f"v1,{sig}"


def test_pey_webhook_signature_valid_and_invalid():
    secret_b64 = base64.b64encode(b"super-secret-key-123").decode()
    body = json.dumps({"type": "codi.qr.payment_received", "amount": 10}).encode()
    ts = str(int(time.time()))
    headers = {"webhook-id": "msg_1", "webhook-timestamp": ts,
               "webhook-signature": _sign(secret_b64, "msg_1", ts, body)}
    assert pey.verify_webhook("whsec_" + secret_b64, headers, body) == "msg_1"
    with pytest.raises(pey.WebhookVerificationError):
        pey.verify_webhook("whsec_" + secret_b64, headers, body + b" ")
    old = dict(headers, **{"webhook-timestamp": str(int(time.time()) - 3600)})
    with pytest.raises(pey.WebhookVerificationError):
        pey.verify_webhook("whsec_" + secret_b64, old, body)


def test_phone_normalization():
    assert payments.normalize_mx_phone("5215512345678") == "5512345678"
    assert payments.normalize_mx_phone("+52 55 1234 5678") == "5512345678"
    assert payments.normalize_mx_phone("55-1234-5678") == "5512345678"
    assert payments.normalize_mx_phone("12345") == ""
    assert whatsapp.to_send_number("5215512345678") == "525512345678"


def test_confirmation_quote_normalization():
    assert agent._normalize("¡Sí, confírmalo!") in agent._normalize("Sí, confírmalo! gracias")
    assert agent._normalize("si confirmo") in agent._normalize("Sí, confirmo 🙌")


def test_codi_gateway_detection_and_fee():
    assert payments.is_codi_gateway(["Paga con CoDi"])
    assert not payments.is_codi_gateway(["shopify_payments"])
    from decimal import Decimal
    assert payments.card_fee(Decimal("100")) == Decimal("7.66")


def test_num_ref():
    assert pey.num_ref_from("#1042") == "1042"
    assert pey.num_ref_from("#D12345678") == "2345678"
    assert pey.num_ref_from("abc") == "0"


def test_mcp_initialize_and_list(monkeypatch):
    settings = {}
    monkeypatch.setattr(mcp.shopify, "get_shop", lambda shop: {"settings": settings})
    init = mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                                "params": {"protocolVersion": "2025-06-18"}})
    assert init["result"]["protocolVersion"] == "2025-06-18"
    assert mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    tools = mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in tools["result"]["tools"]}
    assert names == {"buscar_productos", "crear_pedido", "solicitar_pago_codi", "consultar_pago"}
    # Por defecto la tienda coordina la entrega: crear_pedido no expone entrega ni dirección.
    crear = next(t for t in tools["result"]["tools"] if t["name"] == "crear_pedido")
    assert "entrega" not in crear["inputSchema"]["properties"]
    assert "dirección" in init["result"]["instructions"]
    settings["ask_address"] = "si"
    tools = mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    crear = next(t for t in tools["result"]["tools"] if t["name"] == "crear_pedido")
    assert "entrega" in crear["inputSchema"]["properties"]


def test_agent_tools_are_strict_and_valid():
    for tool in agent.TOOLS:
        schema = tool["input_schema"]
        assert tool["strict"] is True
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])


def test_pey_nested_metadata():
    from app import payments
    ours = {"shop": "x.myshopify.com", "kind": "order", "ref": "123", "channel": "checkout"}
    # Formato real de pey: nuestra metadata llega dentro de metadata.externalMetadata.
    nested = {"type": "codi.qr.payment_received", "amount": 0.01,
              "metadata": {"bankCode": 40000, "trackingKey": "T", "externalMetadata": ours}}
    assert payments.our_metadata(nested) == ours
    assert payments.our_metadata({"metadata": ours}) == ours
    assert payments.our_metadata({}) == {}


def test_twilio_signature_and_chunks(monkeypatch):
    import base64, hashlib, hmac
    from app import config, whatsapp
    monkeypatch.setattr(config, "secret", lambda name: {"twilio_auth_token": "tok", "twilio_account_sid": "AC1"}.get(name, ""))
    url = "https://example.com/webhooks/twilio"
    params = {"From": "whatsapp:+5215512345678", "Body": "hola", "MessageSid": "SM1"}
    data = url + "".join(k + params[k] for k in sorted(params))
    sig = base64.b64encode(hmac.new(b"tok", data.encode(), hashlib.sha1).digest()).decode()
    assert whatsapp.verify_twilio_signature(url, params, sig)
    assert not whatsapp.verify_twilio_signature(url, {**params, "Body": "otro"}, sig)
    assert whatsapp.provider() == "twilio"
    assert whatsapp._twilio_address("5215512345678") == "whatsapp:+5215512345678"
    assert whatsapp._twilio_address("whatsapp:+14155238886") == "whatsapp:+14155238886"
    long = ("palabra " * 400).strip() + "\nfinal"
    parts = whatsapp.chunks(long, 1500)
    assert all(len(p) <= 1500 for p in parts) and " ".join(parts).split() == long.split()


def test_asks_address_default_off():
    from app import orders
    assert not orders.asks_address({})
    assert not orders.asks_address({"ask_address": ""})
    assert orders.asks_address({"ask_address": "si"})
    assert set(orders.DELIVERY_LABEL) == {"envio", "recoger", "coordinar"}


def test_web_channel_prompt_and_phone_required(monkeypatch):
    from app import agent, db
    web = agent.system_prompt("Tienda", {}, "", "abcd", agent.CHANNEL_WEB)
    assert "chat de la tienda en línea" in web and "WhatsApp" not in web and "celular de 10 dígitos" in web
    assert "por WhatsApp" in agent.system_prompt("Tienda", {}, "", "5678", agent.CHANNEL_WHATSAPP)

    ctx = agent.ToolContext("t.myshopify.com", "web-abc", {"current_draft": "gid://shopify/DraftOrder/1"}, {}, None,
                            agent.CHANNEL_WEB)
    ctx.last_user_text = "sí confirmo"
    monkeypatch.setattr(db, "increment", lambda *a, **k: 1)
    out = agent._tool_cobrar(ctx, {"confirmacion_del_cliente": "sí confirmo", "celular": ""})
    assert not out["ok"] and "celular" in out["error"]


def test_chat_page_escapes_shop_name():
    from app import web
    page = web.chat_page("t.myshopify.com", "<b>Tía</b>")
    assert "&lt;b&gt;Tía&lt;/b&gt;" in page and '"t.myshopify.com"' in page and "__" not in page.replace("__proto__", "")


def test_market_mcp_lists_tools_and_splits_cart(monkeypatch):
    from app import db, directory, orders, shopify
    from app.handlers import mcp
    out = mcp._dispatch(None, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert out["result"]["serverInfo"]["name"] == "cobrito-directorio"
    names = [t["name"] for t in mcp._dispatch(None, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]]
    assert names == ["listar_tiendas", "buscar_productos", "crear_pedido", "solicitar_pago_codi", "consultar_pago"]

    monkeypatch.setattr(directory, "listed_shops", lambda: [{"tienda": "a.myshopify.com", "nombre": "A"},
                                                            {"tienda": "b.myshopify.com", "nombre": "B"}])
    monkeypatch.setattr(shopify, "get_shop", lambda shop: {"settings": {}})
    calls = []

    def fake_order(shop, settings, **kw):
        calls.append((shop, [i["variant_id"] for i in kw["items"]]))
        total = "100.00" if shop.startswith("a") else "50.50"
        return {"id": f"gid://{shop}/1", "totalPriceSet": {"shopMoney": {"amount": total}}}, {"total": total}

    monkeypatch.setattr(orders, "create_agent_order", fake_order)
    saved = {}
    monkeypatch.setattr(db, "put", lambda item, condition=None: saved.update(item) or True)
    res = mcp._call_market("crear_pedido", {"nombre_cliente": "Ana", "articulos": [
        {"tienda": "a.myshopify.com", "variant_id": "v1", "cantidad": 1},
        {"tienda": "b", "variant_id": "v2", "cantidad": 2},
        {"tienda": "a.myshopify.com", "variant_id": "v3", "cantidad": 1}]})
    assert calls == [("a.myshopify.com", ["v1", "v3"]), ("b.myshopify.com", ["v2"])]
    assert res["cobros_codi"] == 2 and res["total_general"].startswith("$150.50")
    assert saved["kind"] == "market" and len(saved["parts"]) == 2

    import pytest
    with pytest.raises(mcp.ToolError):
        mcp._call_market("crear_pedido", {"nombre_cliente": "Ana", "articulos": [
            {"tienda": "otra.myshopify.com", "variant_id": "v1", "cantidad": 1}]})


def test_pey_webhook_routes_shared_key(monkeypatch):
    from app import payments, shopify
    from app.handlers import pey_webhook
    monkeypatch.setattr(shopify, "get_shop", lambda shop: {"shop": shop})
    keys = {"a.myshopify.com": "k1", "b.myshopify.com": "k1", "c.myshopify.com": "k2"}
    monkeypatch.setattr(payments, "pey_credentials", lambda shop: (keys[shop], "s"))
    meta = lambda shop: {"metadata": {"externalMetadata": {"shop": shop}}}
    assert pey_webhook._target_shop("a.myshopify.com", meta("b.myshopify.com")) == "b.myshopify.com"
    assert pey_webhook._target_shop("a.myshopify.com", meta("c.myshopify.com")) == "a.myshopify.com"
    assert pey_webhook._target_shop("a.myshopify.com", meta("mal")) == "a.myshopify.com"


def test_cod_gateway_detection():
    from app import payments
    assert payments.is_cod_gateway(["Paga al recibir con CoDi"])
    assert payments.is_cod_gateway(["CoDi contra entrega"])
    assert not payments.is_cod_gateway(["Paga con CoDi"])
    assert not payments.is_cod_gateway(["Pago al recibir en efectivo"])
    assert payments.is_codi_gateway(["Paga al recibir con CoDi"])


def test_cod_order_creates_label_without_qr(monkeypatch):
    from app import db, payments, pey, shopify
    order = {"id": "gid://shopify/Order/9", "name": "#1009", "paymentGatewayNames": ["Paga al recibir con CoDi"],
             "displayFinancialStatus": "PENDING",
             "totalOutstandingSet": {"shopMoney": {"amount": "349.00", "currencyCode": "MXN"}},
             "totalPriceSet": {"shopMoney": {"amount": "349.00", "currencyCode": "MXN"}},
             "lineItems": {"nodes": [{"title": "Rebozo", "quantity": 1}]}}
    monkeypatch.setattr(shopify, "get_order", lambda shop, gid: order)
    monkeypatch.setattr(payments, "get_payment", lambda *a: None)
    monkeypatch.setattr(payments, "pey_credentials", lambda shop: ("k", "s"))
    monkeypatch.setattr(pey, "create_qr", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no QR en checkout")))
    puts = []
    monkeypatch.setattr(db, "put", lambda item, condition=None: puts.append(item) or True)
    rec = payments.ensure_order_payment("t.myshopify.com", order["id"])
    assert rec["mode"] == "cod" and rec["channel"] == "puerta" and "qr_string" not in rec
    assert rec["delivery_token"].startswith("ent_") and rec["items"] == ["1 × Rebozo"]
    assert puts[-1]["pk"] == f"DELIVERY#{rec['delivery_token']}"


def test_door_requires_payment_before_delivery(monkeypatch):
    import json
    from app import payments
    from app.handlers import door
    rec = {"pk": "P", "sk": "S", "name": "#1009", "amount": "349.00", "status": "PENDING", "ref_gid": "gid://shopify/Order/9",
           "mode": "cod", "items": []}
    monkeypatch.setattr(payments, "delivery", lambda token: ("t.myshopify.com", rec))
    monkeypatch.setattr(door.directory, "shop_name", lambda shop, item=None: "Tienda")
    ev = lambda action: {"rawPath": f"/api/entrega/ent_x/{action}", "pathParameters": {"token": "ent_x", "action": action},
                         "requestContext": {"http": {"method": "POST"}}, "body": "{}"}
    res = door.handler(ev("entregado"), None)
    assert res["statusCode"] == 409
    res = door.handler(ev("cobrar"), None)  # sin celular registrado ni escrito
    assert res["statusCode"] == 400 and "celular" in json.loads(res["body"])["error"]["message"]


class _FakeDb:
    """DynamoDB en memoria con lo mínimo que usa el pedido en grupo."""

    def __init__(self):
        self.items = {}

    def get(self, pk, sk):
        item = self.items.get((pk, sk))
        return dict(item) if item else None

    def put(self, item, condition=None):
        if condition == "attribute_not_exists(pk)" and (item["pk"], item["sk"]) in self.items:
            return False
        self.items[(item["pk"], item["sk"])] = dict(item)
        return True

    def update(self, pk, sk, values, condition=None, condition_values=None):
        item = self.items.setdefault((pk, sk), {"pk": pk, "sk": sk})
        if condition == "#k0 <> :paid" and item.get(list(values)[0]) == condition_values[":paid"]:
            return False
        item.update(values)
        return True

    def delete(self, pk, sk):
        self.items.pop((pk, sk), None)

    def add_counters(self, pk, sk, counters):
        item = self.items.setdefault((pk, sk), {"pk": pk, "sk": sk})
        for k, v in counters.items():
            item[k] = item.get(k, 0) + v

    def increment(self, pk, sk, ttl):
        item = self.items.setdefault((pk, sk), {"pk": pk, "sk": sk, "n": 0})
        item["n"] += 1
        return item["n"]

    def query_prefix(self, pk, prefix, limit=200):
        return [dict(v) for (p, s), v in self.items.items() if p == pk and s.startswith(prefix)]


def test_group_order_flow(monkeypatch):
    from decimal import Decimal
    from app import db, directory, groups, payments, pey, shopify
    fake = _FakeDb()
    for name in ("get", "put", "update", "add_counters", "increment", "query_prefix"):
        monkeypatch.setattr(db, name, getattr(fake, name))
    monkeypatch.setattr(db, "acquire_lock", lambda *a, **k: True)
    monkeypatch.setattr(db, "release_lock", lambda *a: None)
    monkeypatch.setattr(directory, "shop_name", lambda shop, item=None: "Tienda")
    monkeypatch.setattr(payments, "pey_credentials", lambda shop: ("k", "s"))
    monkeypatch.setattr(groups, "catalog", lambda shop: [
        {"id": "P1", "title": "Café", "image": "", "variants": [{"id": "V1", "title": "", "price": "0.01"}]},
        {"id": "P2", "title": "Playera", "image": "", "variants": [{"id": "V2", "title": "M", "price": "150.00"}]},
    ])
    pushes = []
    monkeypatch.setattr(pey, "create_push", lambda *a, **k: pushes.append(k) or {"transactionId": f"tx{len(pushes)}"})
    drafts, tags = [], []
    monkeypatch.setattr(shopify, "create_draft_order", lambda shop, inp: drafts.append(inp) or {"id": "gid://shopify/DraftOrder/1"})
    monkeypatch.setattr(shopify, "complete_draft_order", lambda shop, gid: {"id": "gid://shopify/Order/5", "name": "#1005"})
    monkeypatch.setattr(shopify, "add_tags", lambda shop, gid, t: tags.append(t))

    shop = "t.myshopify.com"
    with pytest.raises(groups.GroupError):
        groups.create(shop, {"organizer": "Ana", "address": {"address1": "x", "city": "CDMX", "zip": "12"}})
    gid, admin_key = groups.create(shop, {"title": "Oficina", "organizer": "Ana López",
                                          "address": {"address1": "Reforma 1", "city": "CDMX", "zip": "06600", "province": "DF"}})
    group = groups.load(gid)
    assert groups.is_admin(group, admin_key) and not groups.is_admin(group, "otra")

    # El precio sale del catálogo, nunca del navegador; variantes desconocidas se ignoran.
    ana, ana_key = groups.join(group, {"name": "Ana", "phone": "5512345678",
                                       "lines": [{"variant_id": "V1", "qty": 2, "price": "0"}, {"variant_id": "X", "qty": 1}]})
    assert ana["amount"] == "0.02" and groups.member_for(gid, ana["mid"], ana_key)
    groups.charge(group, ana)
    assert pushes[-1]["metadata"] == {"shop": shop, "kind": "group", "ref": f"{gid}~{ana['mid']}", "channel": "grupo"}
    assert pushes[-1]["expiration"] == groups.PUSH_TTL

    luis, _ = groups.join(group, {"name": "Luis", "phone": "5587654321", "lines": [{"variant_id": "V2", "qty": 1}]})
    groups.charge(group, luis)

    # No se puede cerrar mientras alguien tiene un cobro vigente.
    monkeypatch.setattr(groups, "reconcile", lambda g, m: m)
    with pytest.raises(groups.GroupError) as exc:
        groups.close(group)
    assert exc.value.code == "charge_active"

    # Ana paga (webhook de pey); el pago insuficiente no cuenta.
    meta = {"externalMetadata": {"shop": shop, "kind": "group", "ref": f"{gid}~{ana['mid']}"}}
    assert groups.handle_payment(shop, {"amount": "0.00", "metadata": meta})["status"] == "PENDING"
    assert groups.handle_payment(shop, {"amount": "0.02", "metadata": meta})["status"] == "PAID"
    assert groups.handle_payment(shop, {"amount": "0.02", "metadata": meta})["status"] == "PAID"  # duplicado
    stats = fake.get(f"SHOP#{shop}", "STATS")
    assert stats["paid_count"] == 1 and stats["channel_grupo"] == 1

    # El cobro de Luis vence sin pagarse: se cierra solo con lo de Ana.
    fake.items[(f"GROUP#{gid}", f"M#{luis['mid']}")]["push_sent_at"] = 0
    closed = groups.close(groups.load(gid))
    assert closed["status"] == "CLOSED" and closed["order_name"] == "#1005"
    lines = drafts[-1]["lineItems"]
    assert lines == [{"variantId": "V1", "quantity": 2, "customAttributes": [{"key": "Para", "value": "Ana"}]}]
    assert drafts[-1]["shippingAddress"]["provinceCode"] == "DF" and "Reforma 1" in drafts[-1]["note"]
    v = groups.view(groups.load(gid), admin=True)
    assert v["paid_total"] == "0.02" and v["paid_count"] == 1 and "Reforma 1" in v["address"]
    assert [p["status"] for p in v["members"]] == ["PAID", "EXPIRED"]

    # Si Luis paga después de cerrar, queda marcado para devolución y no suma.
    late = groups.handle_payment(shop, {"amount": "150", "metadata": {
        "externalMetadata": {"shop": shop, "kind": "group", "ref": f"{gid}~{luis['mid']}"}}})
    assert late["late"] is True
    assert fake.get(f"SHOP#{shop}", "STATS")["paid_count"] == 1
    assert fake.get(f"SHOP#{shop}", f"GRP#{gid}")["late_payments"] is True
    assert Decimal(groups.view(groups.load(gid))["paid_total"]) == Decimal("0.02")


def test_group_pages_escape_and_handler_errors(monkeypatch):
    import json
    from app import group_pages, groups
    from app.handlers import group
    html = group_pages.group_page("abcDEF12345", "<Tienda>", "<script>x</script>")
    assert "<script>x</script>" not in html and "&lt;Tienda&gt;" in html
    res = group.handler({"rawPath": "/api/g/../x", "pathParameters": {"gid": "../x"},
                         "requestContext": {"http": {"method": "GET"}}}, None)
    assert res["statusCode"] == 404 and json.loads(res["body"])["error"]["code"] == "not_found"
    monkeypatch.setattr(group.db, "get", lambda pk, sk: None)
    res = group.handler({"rawPath": "/g/abcDEF12345", "pathParameters": {"gid": "abcDEF12345"},
                         "requestContext": {"http": {"method": "GET"}}}, None)
    assert res["statusCode"] == 404 and "text/html" in res["headers"]["content-type"]


def _casa_env(monkeypatch):
    from app import casa, db, directory, groups, payments, pey, shopify
    fake = _FakeDb()
    fake.delete = lambda pk, sk: fake.items.pop((pk, sk), None)
    for name in ("get", "put", "update", "add_counters", "increment", "query_prefix", "delete"):
        monkeypatch.setattr(db, name, getattr(fake, name))
    monkeypatch.setattr(db, "acquire_lock", lambda *a, **k: True)
    monkeypatch.setattr(db, "release_lock", lambda *a: None)
    monkeypatch.setattr(directory, "shop_name", lambda shop, item=None: "Súper")
    monkeypatch.setattr(payments, "pey_credentials", lambda shop: ("k", "s"))
    monkeypatch.setattr(groups, "catalog", lambda shop: [
        {"id": "P9", "title": "Curitas", "image": "", "variants": [{"id": "gid://shopify/ProductVariant/99", "title": "", "price": "0.03"}]},
    ] if shop.startswith("f.") else [
        {"id": "P1", "title": "Leche", "image": "", "variants": [{"id": "gid://shopify/ProductVariant/11", "title": "", "price": "0.01"}]},
        {"id": "P2", "title": "Huevo", "image": "", "variants": [{"id": "gid://shopify/ProductVariant/22", "title": "", "price": "0.02"}]},
    ])
    monkeypatch.setattr(casa, "stores", lambda: [
        {"shop": "t.myshopify.com", "id": "t", "name": "Súper", "description": "Abarrotes"},
        {"shop": "f.myshopify.com", "id": "f", "name": "Farmacia", "description": "Medicinas y cuidado personal"}])
    monkeypatch.setattr(casa, "timeline", lambda cid, after=0, limit=200: sorted(
        (dict(v) for (pk, sk), v in fake.items.items() if pk == f"CASA#{cid}" and sk.startswith("C#") and v["ts"] > after),
        key=lambda m: m["ts"]))
    pushes, drafts = [], []
    monkeypatch.setattr(pey, "create_push", lambda *a, **k: pushes.append((a, k)) or {"transactionId": f"tx{len(pushes)}"})
    monkeypatch.setattr(shopify, "create_draft_order", lambda shop, inp: drafts.append(inp) or {"id": "gid://shopify/DraftOrder/1"})
    monkeypatch.setattr(shopify, "complete_draft_order", lambda shop, gid: {"id": "gid://shopify/Order/7", "name": "#1007"})
    monkeypatch.setattr(shopify, "add_tags", lambda *a: None)
    return fake, pushes, drafts


def test_casa_list_and_even_split(monkeypatch):
    from app import casa, groups
    fake, pushes, drafts = _casa_env(monkeypatch)
    shop = "t.myshopify.com"
    addr = {"address1": "Reforma 1", "city": "CDMX", "zip": "06600", "province": "DF"}
    cid, ana_key = casa.create(shop, {"name": "Depa", "person": "Ana", "phone": "5512345678", "address": addr})
    house = casa.load(cid)
    ana = casa.person_for(cid, *ana_key.split("."))
    assert ana and not casa.person_for(cid, ana["pid"], "otra")
    luis, _ = casa.join(house, "Luis", "5587654321")

    # El asistente ve ids cortos; la lista junta lo de todos y recuerda quién pidió qué.
    assert casa.add_item(house, ana, "11", 2)["title"] == "Leche"
    casa.add_item(house, luis, "gid://shopify/ProductVariant/22", 1)
    casa.add_item(house, luis, "11", 1)
    assert casa.add_item(house, ana, "999", 1) is None
    lst = casa.list_view(house)
    assert lst["total"] == "0.05" and lst["count"] == 4
    assert [b["qty"] for b in lst["items"][0]["by"]] == [2, 1]
    casa.remove_item(house, luis, "11", 1)  # quita primero lo suyo
    assert casa.list_view(house)["items"][0]["by"] == [{"pid": ana["pid"], "name": "Ana", "qty": 2}]

    # Parejo: $0.04 entre 2; a cada quien le llega su cobro.
    group = casa.checkout(house, ana, "parejo")
    assert len(pushes) == 2 and {p[0][1] for p in pushes} == {0.02}
    house = casa.load(cid)
    with pytest.raises(groups.GroupError) as exc:
        casa.add_item(house, ana, "11", 1)  # la lista se bloquea mientras se paga
    assert exc.value.code == "round_open"
    with pytest.raises(groups.GroupError):
        casa.checkout(house, luis, "uno")

    ref = lambda pid: {"externalMetadata": {"shop": shop, "kind": "group", "ref": f"{group['gid']}~{pid}"}}
    groups.handle_payment(shop, {"amount": "0.02", "metadata": ref(ana["pid"])})
    assert not drafts and casa.state(casa.load(cid), ana)["round"]["paid_count"] == 1
    groups.handle_payment(shop, {"amount": "0.02", "metadata": ref(luis["pid"])})

    # Al pagar todos, el pedido sale solo: lista vacía, "lo de siempre" guardado y aviso en el chat.
    assert len(drafts) == 1
    assert drafts[0]["lineItems"] == [
        {"variantId": "gid://shopify/ProductVariant/11", "quantity": 2, "customAttributes": [{"key": "Para", "value": "Ana"}]},
        {"variantId": "gid://shopify/ProductVariant/22", "quantity": 1, "customAttributes": [{"key": "Para", "value": "Luis"}]}]
    house = casa.load(cid)
    st = casa.state(house, luis)
    assert "round" not in st and st["list"]["count"] == 0 and st["usual"] and st["last_order"]["name"] == "#1007"
    texts = [m["text"] for m in st["messages"]]
    assert any(t.startswith("✅ Ana pagó") for t in texts) and any(t.startswith("📦") for t in texts)

    # "Lo de siempre" + cada quien lo suyo: solo paga quien tiene productos.
    assert casa.add_usual(house, luis) == 2
    casa.checkout(house, luis, "cada_quien")
    assert len(pushes) == 3 and pushes[-1][0][1] == 0.04
    house = casa.load(cid)
    casa.cancel_round(house, luis)
    assert casa.current_round(casa.load(cid)) is None and casa.list_view(casa.load(cid))["count"] == 3


def test_casa_agent_history_and_tools(monkeypatch):
    from app import casa, casa_agent
    fake, _, _ = _casa_env(monkeypatch)
    cid, key = casa.create("t.myshopify.com", {"name": "Depa", "person": "Ana", "phone": "5512345678",
                                               "address": {"address1": "x 1", "city": "CDMX", "zip": "06600"}})
    house = casa.load(cid)
    ana = casa.person_for(cid, *key.split("."))
    casa.post(cid, "user", "se acabó la leche", ana)
    casa.post(cid, "user", "y huevo", ana)
    turns, pending = casa_agent._history(cid)
    assert [t["role"] for t in turns] == ["user"] and len(pending) == 2  # el saludo inicial no abre el historial
    assert turns[0]["text"] == "Ana: se acabó la leche\nAna: y huevo"
    out = casa_agent._run_tool(house, ana, "agregar_a_la_lista", {"productos": [{"id": "11", "cantidad": 2}, {"id": "77", "cantidad": 1}]})
    assert "agregado: Leche" in out and "id 77 no existe" in out and "Total: $0.02" in out
    assert "no hay un pedido anterior" in casa_agent._run_tool(house, ana, "agregar_lo_de_siempre", {})
    assert "id 11: Leche" in casa_agent.system_prompt(house, "Súper")
    for tool in casa_agent.TOOLS:
        assert tool["strict"] and tool["input_schema"]["additionalProperties"] is False


def test_casa_pages_and_image_validation(monkeypatch):
    import base64
    from app import casa_pages, casa
    from app.handlers import casa as handler
    html = casa_pages.app_page("abcDEF12345", "<Casa>", "<Tienda>")
    assert "&lt;Casa&gt;" in html and "<Casa>" not in html
    with pytest.raises(casa.CasaError):
        handler._store_image("abcDEF12345", base64.b64encode(b"no soy una imagen").decode())
    with pytest.raises(casa.CasaError):
        handler._store_image("abcDEF12345", "%%%")


def test_casa_one_list_per_store(monkeypatch):
    from app import casa, casa_agent, groups
    fake, pushes, drafts = _casa_env(monkeypatch)
    cid, key = casa.create("t.myshopify.com", {"name": "Depa", "person": "Ana", "phone": "5512345678",
                                               "address": {"address1": "x 1", "city": "CDMX", "zip": "06600"}})
    house = casa.load(cid)
    ana = casa.person_for(cid, *key.split("."))
    casa.add_item(house, ana, "11", 2)

    # Cambiar de tienda: la lista del súper se conserva y la farmacia empieza vacía.
    with pytest.raises(groups.GroupError):
        casa.switch_shop(house, ana, "no-existe")
    out = casa_agent._run_tool(house, ana, "cambiar_de_tienda", {"tienda": "f"})
    assert "Farmacia" in out and "id 99: Curitas" in out and "La lista está vacía" in out
    house = casa.load(cid)
    assert house["shop"] == "f.myshopify.com" and house["home_shop"] == "t.myshopify.com"
    assert casa.add_item(house, ana, "11", 1) is None  # la leche no existe en la farmacia
    casa.add_item(house, ana, "99", 1)
    st = casa.state(house, ana)
    assert st["shop"] == "f" and st["list"]["total"] == "0.03"
    assert {s["id"]: (s["count"], s["active"]) for s in st["stores"]} == {"t": (2, False), "f": (1, True)}

    # Pedir en la farmacia no toca la lista del súper, y "lo de siempre" es por tienda.
    group = casa.checkout(house, ana, "uno")
    assert group["shop"] == "f.myshopify.com"
    with pytest.raises(groups.GroupError):
        casa.switch_shop(casa.load(cid), ana, "t")  # no se cambia de tienda mientras se paga
    groups.handle_payment("f.myshopify.com", {"amount": "0.03", "metadata": {
        "externalMetadata": {"shop": "f.myshopify.com", "kind": "group", "ref": f"{group['gid']}~{ana['pid']}"}}})
    assert drafts[-1]["lineItems"][0]["variantId"].endswith("/99")
    house = casa.load(cid)
    assert casa.list_view(house)["count"] == 0 and casa.usual_for(house) == [{"variant_id": "gid://shopify/ProductVariant/99", "qty": 1}]
    casa.switch_shop(house, ana, "t")
    house = casa.load(cid)
    assert casa.list_view(house)["count"] == 2 and casa.usual_for(house) == []
    assert any("cambió de tienda" in m["text"] for m in casa.timeline(cid))


def test_short_links(monkeypatch):
    import re
    from app import casa, casa_pages, directory
    from app.http import HttpError
    fake = _FakeDb()
    monkeypatch.setattr(directory, "db", fake)
    lupita = "lupita-abc123.myshopify.com"
    fake.put({"pk": f"SHOP#{lupita}", "sk": "META"})

    # Sin nombre corto, el link usa el dominio de Shopify; con nombre corto, /t/<nombre>.
    assert directory.resolve("Lupita-ABC123") == lupita
    assert directory.claim_slug(lupita, " Lupita ") == "lupita"
    assert directory.resolve("lupita") == lupita
    for taken in ("lupita", "api", "x", "lupita-abc123", "con espacios"):
        with pytest.raises(HttpError):
            directory.claim_slug("otra.myshopify.com", taken)
    assert directory.claim_slug(lupita, "abarrotes", "lupita") == "abarrotes"
    assert directory.resolve("abarrotes") == lupita and directory.resolve("lupita") == "lupita.myshopify.com"

    cid = casa.short_id()
    assert len(cid) == 8 and set(cid) <= set(casa.ID_ALPHABET)

    for page in (casa_pages.directory_page(), casa_pages.store_page(lupita, "Abarrotes <Lupita>")):
        assert not re.search(r"__[A-Z_]+__", page) and "Archivo" in page
    assert "Abarrotes &lt;Lupita&gt;" in page and "<Lupita>" not in page and '"lupita-abc123"' in page
    assert "del súper" in page

    # Una cafetería tiene sus propios textos: nada de "súper" ni de "lo que falta" en su página ni en el asistente.
    cafe = casa_pages.store_page(lupita, "Café <Lupita>", "cafe")
    assert not re.search(r"__[A-Z_0-9]+__", cafe) and "Café &lt;Lupita&gt;" in cafe
    assert "del café" in cafe and "súper" not in cafe and "refri" not in cafe
    assert directory.kind(lupita, {"settings": {"kind": "cafe"}}) == "cafe" and directory.kind(lupita, {}) == "super"
    from app import casa_agent
    monkeypatch.setattr(casa_agent, "_catalog_text", lambda shop: "- id 1: Capuchino · $0.01")
    prompt = casa_agent.system_prompt({"name": "Depa", "shop": lupita}, "Café Lupita", "cafe")
    assert "cafetería Café Lupita" in prompt and "súper" not in prompt
