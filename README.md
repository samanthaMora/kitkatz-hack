# Cobrito · Cobros CoDi con IA para Shopify

Cobrito permite que una tienda de Shopify cobre con **CoDi** (Banco de México) en tres canales:

1. **Checkout de Shopify**: método de pago "Paga con CoDi". En la página de gracias, el cliente recibe la solicitud de cobro en su app bancaria o escanea un QR. Cuando paga, el pedido se marca como pagado automáticamente.
2. **Vendedora con IA (Claude) en un chat web**: sin instalar nada, el cliente abre `/chat/<tienda>`; el agente busca en el catálogo real, arma el pedido, pide confirmación explícita y envía el cobro CoDi a la app bancaria del cliente. El mismo agente funciona por WhatsApp (Meta Cloud API o Twilio).
3. **Servidor MCP**: cualquier asistente de IA puede comprar en la tienda. La persona aprueba el pago en su app bancaria; la IA nunca toca el dinero.

Incluye un panel para el comercio dentro de Shopify Admin y una pantalla en vivo de pagos.

## Arquitectura

- **AWS CDK (Python)**: toda la infraestructura (`infra/`).
- **API Gateway (HTTP API) + AWS Lambda (Python 3.12, arm64)**: `backend/app/handlers/`.
- **DynamoDB**: tabla única para pagos, conversaciones, deduplicación y límites de uso.
- **Secrets Manager**: llaves de Shopify, pey, Anthropic y WhatsApp/Twilio.
- **pey**: API de CoDi (QR y notificación push) con webhooks firmados (Standard Webhooks) y conciliación de respaldo.
- **Shopify**: app con instalación administrada, token exchange y extensión de checkout UI (`cobrito/`).
- **Claude (Anthropic API)**: agente vendedor con herramientas estrictas. El cobro solo procede con la confirmación textual del cliente, y esa regla se valida en código.

## Estructura

```
backend/   código de las Lambdas (app/) y pruebas (tests/)
infra/     stack de AWS CDK
cobrito/   app de Shopify y extensión de la página de gracias
scripts/   construir la capa de dependencias, guardar llaves, catálogo de demo
```

## Despliegue

```bash
python3 -m venv .venv && .venv/bin/pip install -r infra/requirements.txt -r backend/requirements.txt
scripts/build_layer.sh
cd infra && cdk deploy
.venv/bin/python scripts/set_secrets.py       # las llaves se capturan sin mostrarse y se guardan en Secrets Manager
cd cobrito && shopify app deploy
```

## Pruebas

```bash
cd backend && TABLE_NAME=x AWS_DEFAULT_REGION=us-east-1 ../.venv/bin/python -m pytest -q tests
```

Proyecto para el Hackatón México 2026.
