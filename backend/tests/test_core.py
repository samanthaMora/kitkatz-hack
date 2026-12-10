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
