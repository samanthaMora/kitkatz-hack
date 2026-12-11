# Cobrito · Pedido en grupo con CoDi

**Pidan juntos. Cada quien paga lo suyo.**

En la oficina, la familia o con los vecinos, siempre hay alguien que junta el pedido de todos, lo paga con su dinero y luego persigue a cada quien: *"¿me pasas tus $180?"*. Cobrito le da a cualquier tienda Shopify en México una página de **pedidos en grupo**: cada persona elige lo suyo y recibe **su propio cobro CoDi** en la app de su banco. La tienda recibe **un solo pedido, ya pagado**.

## Cómo funciona

1. **Alguien crea el pedido** en la página de la tienda (`/grupo/<tienda>`), escribe a dónde se envía y comparte el link en el grupo de WhatsApp.
2. **Cada quien abre el link** sin instalar nada, elige sus productos del catálogo real de Shopify y escribe su nombre y celular.
3. **Le llega el cobro CoDi de su parte** a su app bancaria, con 6 minutos para aprobarlo. Quien abrió el link en la computadora puede pagar con QR.
4. **Todos ven en vivo quién ya pagó**: ✅ Ana · ✅ Luis · ⏳ Caro.
5. **Quien organiza cierra el pedido** y Shopify recibe un solo pedido pagado. Cada producto dice para quién es y la nota del pedido trae el desglose. Lo de quien no pagó se queda fuera y no se le cobra nada.

**Por qué CoDi:** la tienda le cobra directo al banco de cada persona con solo su número de celular, y el pago se confirma en segundos. Nadie pone dinero por los demás, nadie pasa CLABEs y nadie revisa capturas de transferencias.

## Pruébalo

- Tienda de demostración: https://sm0el0cj3j.execute-api.us-east-1.amazonaws.com/grupo/kitkatz-qqxbczsy
- Se necesita una app bancaria con CoDi. En la tienda de demostración todos los productos cuestan $0.01, así que se puede probar con pagos reales.
- Para simular a varias personas, abre el link del grupo en otro celular o en una ventana privada.

## Para la tienda

- **Panel dentro de Shopify Admin**: el link de su página, los grupos con su avance y los pagos recibidos.
- **Botón "Pedir en grupo"** para la tienda en línea (extensión de tema): un botón flotante y un bloque para la página de producto.
- Precios de la tienda y sin comisiones de tarjeta.

## Arquitectura

```
Navegador ──► API Gateway (HTTP API) ──► Lambda (Python 3.12) ──► DynamoDB
                                           │        ▲
                        Shopify Admin API ◄┘        │ webhook firmado
                                           pey (CoDi) ┘
```

- **AWS CDK (Python)**: toda la infraestructura (`infra/stack.py`).
- **API Gateway + AWS Lambda (Python 3.12, arm64)**: una función por área (`backend/app/handlers/`). El pedido en grupo vive en `group.py`.
- **DynamoDB** (tabla única):
  - `GROUP#<id> / META`: el grupo (tienda, título, quién organiza, dirección, estado).
  - `GROUP#<id> / M#<persona>`: lo que eligió cada persona, su monto y el estado de su cobro.
  - `SHOP#<tienda> / GRP#<id>`: índice para el panel de la tienda.
- **pey (CoDi)**: cobro a la app bancaria (`/codi/pn`) o QR (`/codi/qr`). El webhook de pey, con firma Standard Webhooks, confirma cada pago. Si un webhook se pierde, la página concilia consultando el estado en pey.
- **Shopify**: app con token exchange. Al cerrar el grupo se crea un borrador de pedido con lo de quienes pagaron (`draftOrderCreate`) y se completa como pagado (`draftOrderComplete`).
- **Secrets Manager**: llaves de Shopify y pey.

## Seguridad

- **Precios:** el monto de cada persona se calcula en el servidor con los precios de Shopify. El navegador nunca manda precios.
- **Llaves de acceso:**
  - El link del grupo se puede compartir.
  - Cerrar el pedido requiere la llave de quien organiza, que se guarda solo en su navegador; en la base de datos solo queda su hash.
  - Cada persona tiene su propia llave para reenviar su cobro.
- **Cobros que siguen activos:** no se puede cerrar el pedido mientras alguien tiene un cobro vigente. Si alguien paga después del cierre, el pago queda marcado en el panel para devolverlo.
- **Pagos repetidos:** cada pago se procesa una sola vez aunque el webhook de pey llegue repetido.
- **Límites de uso:** máximo 4 cobros por celular por hora y 40 personas por grupo.
- **Datos personales:**
  - Al resto del grupo solo se le muestra el nombre de cada persona y lo que eligió. La dirección la ven quien organiza y la tienda.
  - El celular completo se guarda solo hasta que la persona paga; después quedan sus últimos 4 dígitos.
  - Los grupos se borran solos a los 60 días.

## Estructura

```
backend/   código de las Lambdas (app/) y pruebas (tests/)
  app/groups.py        lógica del pedido en grupo
  app/group_pages.py   página de la tienda y página del grupo
  app/handlers/group.py
infra/     stack de AWS CDK
cobrito/   app de Shopify: extensión de la página de gracias y botón "Pedir en grupo"
scripts/   capa de dependencias, captura de llaves, catálogo de demostración
```

## Despliegue

```bash
python3 -m venv .venv && .venv/bin/pip install -r infra/requirements.txt -r backend/requirements.txt
scripts/build_layer.sh
cd infra && cdk deploy
.venv/bin/python scripts/set_secrets.py   # las llaves se capturan sin mostrarse y se guardan en Secrets Manager
.venv/bin/python scripts/seed_super.py    # catálogo de súper de demostración, todo a $0.01
cd cobrito && shopify app deploy
```

Después, en el portal de pey registra el webhook `https://<api>/webhooks/pey/<tienda>.myshopify.com`. La URL exacta aparece en el panel de Cobrito.

## Pruebas

```bash
cd backend && TABLE_NAME=x AWS_DEFAULT_REGION=us-east-1 ../.venv/bin/python -m pytest -q tests
```

Las pruebas cubren el flujo completo del grupo: precios desde el catálogo, cobro, pago parcial y duplicado, bloqueo del cierre con cobros activos, pedido único con lo de cada quien y pago tardío.

## Otros componentes del repositorio

El proyecto reutiliza piezas construidas antes durante el hackatón: cobro CoDi en el checkout de Shopify (página de gracias), vendedora con IA (Claude) por chat web y WhatsApp, conector MCP para asistentes de IA y pago al recibir con CoDi. Ese código sigue en el repositorio, pero el producto que se presenta es **Pedido en grupo**.

Proyecto para el Hackatón México 2026.
