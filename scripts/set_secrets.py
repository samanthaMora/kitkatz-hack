#!/usr/bin/env python3
"""Guarda las llaves del proyecto en AWS Secrets Manager sin que pasen por el chat ni por el código.

Uso:  .venv/bin/python scripts/set_secrets.py            (pide las que falten)
      .venv/bin/python scripts/set_secrets.py --all      (permite cambiar todas)
Enter vacío = conservar el valor actual.
Para WhatsApp basta UN proveedor: Twilio o Meta (deja vacío el otro).
"""
import getpass
import json
import subprocess
import sys

import boto3

STACK = "CodiShopStack"

FIELDS = [
    ("shopify_api_key", "Shopify: Client ID de la app", False),
    ("shopify_api_secret", "Shopify: Client secret de la app", True),
    ("pey_api_key", "pey: API key (portal.pey.mx → Developer)", True),
    ("pey_webhook_secret", "pey: secreto del webhook (whsec_…)", True),
    ("anthropic_api_key", "Anthropic: API key (console.anthropic.com)", True),
    ("twilio_account_sid", "Twilio: Account SID (empieza con AC…, en console.twilio.com)", False),
    ("twilio_auth_token", "Twilio: Auth Token (console.twilio.com → Account info)", True),
    ("twilio_whatsapp_from", "Twilio: número de WhatsApp (sandbox: whatsapp:+14155238886)", False),
    ("whatsapp_token", "WhatsApp: access token (Meta → WhatsApp → API Setup)", True),
    ("whatsapp_verify_token", "WhatsApp: verify token (invéntalo, lo usarás en Meta)", False),
    ("whatsapp_app_secret", "WhatsApp: App secret (Meta → App settings → Basic)", True),
    ("whatsapp_phone_number_id", "WhatsApp: Phone number ID", False),
    ("default_shop", "Tienda de la demo (tu-tienda.myshopify.com)", False),
]


def secret_arn() -> str:
    cf = boto3.client("cloudformation")
    outputs = cf.describe_stacks(StackName=STACK)["Stacks"][0]["Outputs"]
    return next(o["OutputValue"] for o in outputs if o["OutputKey"] == "SecretArn")


def main() -> None:
    ask_all = "--all" in sys.argv
    # --only llave1,llave2: pregunta solo esas (aunque ya estén configuradas).
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    sm = boto3.client("secretsmanager")
    arn = secret_arn()
    try:
        current = json.loads(sm.get_secret_value(SecretId=arn)["SecretString"])
        if not isinstance(current, dict):
            current = {}
    except (json.JSONDecodeError, sm.exceptions.ResourceNotFoundException):
        current = {}

    print("Enter vacío = conservar el valor actual.\n")
    for key, label, hidden in FIELDS:
        if only is not None and key not in only:
            continue
        has = bool(current.get(key))
        if has and not ask_all and only is None:
            print(f"✓ {label}: ya configurado")
            continue
        suffix = " [configurado]" if has else ""
        value = (getpass.getpass if hidden else input)(f"{label}{suffix}: ").strip()
        if value:
            current[key] = value
    sm.put_secret_value(SecretId=arn, SecretString=json.dumps(current))
    missing = [label for key, label, _ in FIELDS if not current.get(key)]
    print("\nGuardado en Secrets Manager.")
    if missing:
        print("Faltan (puedes volver a correr el script después):")
        for m in missing:
            print("  -", m)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelado.")
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
