# Cobrito · Las IAs compran en tiendas mexicanas y pagan con CoDi

Cobrito convierte cualquier tienda de Shopify en una tienda que los asistentes de IA pueden encontrar y comprar, con pago **CoDi** (Banco de México). La persona aprueba cada pago en su app bancaria: **la IA nunca toca el dinero**.

1. **Directorio Cobrito para asistentes de IA (MCP)**: un solo conector (`/mcp`) busca en todas las tiendas que usan Cobrito a la vez, arma un carrito con productos de varias tiendas (un pedido por tienda) y cada tienda envía su propio cobro CoDi, directo a su cuenta. También hay un conector por tienda (`/mcp/<tienda>`).
2. **Vendedora con IA (Claude) en un chat web**: sin instalar nada, el cliente abre `/chat/<tienda>`; el agente busca en el catálogo real, arma el pedido, pide confirmación explícita y envía el cobro CoDi a la app bancaria del cliente. El mismo agente funciona por WhatsApp (Meta Cloud API o Twilio).
3. **CoDi en el checkout de Shopify**: método de pago "Paga con CoDi". En la página de gracias, el cliente recibe la solicitud de cobro en su app bancaria o escanea un QR. Cuando paga, el pedido se marca como pagado automáticamente.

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
