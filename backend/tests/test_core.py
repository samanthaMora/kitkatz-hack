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


def test_mcp_initialize_and_list():
    init = mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                                "params": {"protocolVersion": "2025-06-18"}})
    assert init["result"]["protocolVersion"] == "2025-06-18"
    assert mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    tools = mcp._dispatch("demo.myshopify.com", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in tools["result"]["tools"]}
    assert names == {"buscar_productos", "crear_pedido", "solicitar_pago_codi", "consultar_pago"}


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
