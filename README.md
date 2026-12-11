# Cobrito · La lista del súper de la casa, con IA y CoDi

**La lista del súper de tu casa, platicando.**

En toda casa (familia, roomies, pareja) la lista del súper vive en un papelito en el refri o regada en un chat. Alguien la junta, hace el pedido, paga todo y luego persigue a cada quien: *"¿me pasas tu parte?"*, *"te mando mi CLABE"*.

Cobrito es una app web donde quienes viven juntos comparten **una sola lista** con un **asistente de inteligencia artificial**. Cualquiera escribe *"se acabó la leche"* y queda apuntado. Cuando quieren, piden en una tienda Shopify y a cada quien le llega **su cobro CoDi** a la app de su banco. La tienda recibe **un solo pedido, ya pagado**.

## Cómo funciona

1. **Creas tu casa** en la página de la tienda (`/t/<tienda>`) y compartes el link. Se abre desde el celular como una app, sin descargar nada.
2. **Cualquiera le dice al asistente qué falta**: *"se acabó la leche y el huevo"*, *"agrega lo del desayuno"*, *"mejor dos"*, o le manda **foto de la lista escrita a mano**. Claude entiende, encuentra los productos reales del catálogo de Shopify y mantiene la lista compartida. También se puede agregar a mano.
3. **Al pedir, eligen cómo pagar**: una persona paga todo, parejo entre todos o cada quien lo suyo.
4. **A cada quien le llega su cobro CoDi** a su app bancaria, con 6 minutos para aprobarlo. Todos ven en vivo quién ya pagó.
5. **Cuando todos aprueban, el pedido sale solo**: Shopify recibe un pedido pagado, con quién pidió cada cosa. La próxima vez basta decir *"lo de siempre"*.

**Varias tiendas:** cualquier tienda Shopify que instala Cobrito aparece en el directorio de la portada (`/`), con su propio link corto (`/t/<nombre>`). La casa elige en qué tienda pide y puede cambiar cuando quiera, desde la app o diciéndoselo al asistente. Cada tienda guarda su propia lista, recibe su propio pedido y cobra directo a su cuenta.

**Por qué CoDi:** la tienda le cobra directo al banco de cada persona con solo su número de celular, y el pago se confirma en segundos. Nadie pone dinero por los demás, nadie pasa CLABEs y nadie revisa capturas de transferencias.

**La IA nunca toca el dinero:** el asistente solo puede agregar o quitar productos de la lista. El pago lo inicia una persona con un botón y cada quien lo aprueba en su banco.

## Pruébalo

- Portada y directorio de tiendas: https://cobrito-mx.netlify.app
- Tiendas de demostración: un súper con 123 productos, https://cobrito-mx.netlify.app/t/kitkatz, y una cafetería con 33, https://cobrito-mx.netlify.app/t/cafe. Son dos tiendas Shopify distintas: la misma casa puede pedir en las dos, y cada tienda guarda su propia lista.
- El dominio corto es un sitio de Netlify que solo reenvía todo a la API en AWS ([netlify/public/_redirects](netlify/public/_redirects)); la app completa corre en API Gateway + Lambda: https://sm0el0cj3j.execute-api.us-east-1.amazonaws.com
- Se necesita una app bancaria con CoDi. En las tiendas de demostración todos los productos cuestan $0.01, así que se puede probar con pagos reales.
- Los productos son genéricos, sin marcas. Las fotos vienen de Wikimedia Commons con licencia libre y el crédito de cada autor va en la descripción del producto ([scripts/catalogo_super.json](scripts/catalogo_super.json), [scripts/catalogo_cafe.json](scripts/catalogo_cafe.json)).
- Para simular a varias personas, abre el link de la casa en otro celular o en una ventana privada y únete con otro nombre.

## Para la tienda

- **Registro automático**: al instalar la app y conectar su cuenta de pey, la tienda aparece en el directorio.
- **Panel dentro de Shopify Admin**: el link de su página, su descripción para el directorio, los pedidos con su avance y los pagos recibidos.
- **Botón para la tienda en línea** (extensión de tema) que lleva a "el súper de la casa".
- Pedidos más grandes, ya pagados y sin comisiones de tarjeta.

## Arquitectura

```
App web ──► API Gateway (HTTP API) ──► Lambda (Python 3.12) ──► DynamoDB
                                         │   │        ▲
                                         │   └─► Lambda del asistente ──► Claude (Anthropic API)
                      Shopify Admin API ◄┘            │ webhook firmado
                                             pey (CoDi) ┘
```

- **AWS CDK (Python)**: toda la infraestructura (`infra/stack.py`).
- **API Gateway + AWS Lambda (Python 3.12, arm64)**: `backend/app/handlers/`. La app de la casa vive en `casa.py`; el asistente corre aparte en `casa_worker.py` para que la app responda al instante.
- **DynamoDB** (tabla única):
  - `CASA#<id>`: la casa, sus personas, los productos de la lista (con quién pidió cada uno), el chat compartido y las fotos (que se borran en 24 h).
  - `GROUP#<id>`: cada ronda de pago, con la parte de cada persona y el estado de su cobro.
- **Claude (Anthropic API)**: recibe el catálogo, la lista actual y los últimos mensajes del chat, y responde usando tres herramientas estrictas: agregar, quitar y "lo de siempre". Lee fotos de listas escritas a mano.
- **pey (CoDi)**: cobro a la app bancaria (`/codi/pn`) o QR (`/codi/qr`). El webhook de pey, con firma Standard Webhooks, confirma cada pago. Si un webhook se pierde, la app concilia consultando el estado en pey.
- **Shopify**: app con token exchange. Cuando todos pagan se crea un borrador de pedido (`draftOrderCreate`) y se completa como pagado (`draftOrderComplete`).
- **Secrets Manager**: llaves de Shopify, pey y Anthropic.

## Seguridad

- **Precios:** los montos se calculan en el servidor con los precios de Shopify. Ni el navegador ni el asistente mandan precios.
- **El asistente no puede cobrar:** sus herramientas solo modifican la lista, y solo con productos que existen en el catálogo.
- **La lista se bloquea mientras se paga**, para que el pedido sea exactamente lo que se cobró.
- **Llaves de acceso:** cada persona tiene una llave guardada en su navegador; en la base de datos solo queda su hash.
- **Pagos repetidos o tardíos:** cada pago se procesa una sola vez aunque el webhook llegue repetido. Si alguien paga después de que el pedido se canceló o cerró, el pago queda marcado en el panel para devolverlo.
- **Límites de uso:** mensajes y fotos por casa por día, 10 cobros por celular por hora y 12 personas por casa.
- **Datos personales:**
  - Nadie ve el celular de otra persona.
  - Claude no recibe celulares ni direcciones.
  - Las fotos se borran a las 24 horas y la casa completa a los 180 días.

## Estructura

```
backend/   código de las Lambdas (app/) y pruebas (tests/)
  app/casa.py          casa, personas, lista compartida, chat y pagos
  app/casa_agent.py    el asistente (Claude) y sus herramientas
  app/casa_pages.py    página de la tienda y app de la casa
  app/groups.py        motor de cobros por persona y pedido único en Shopify
  app/handlers/        casa.py (API), casa_worker.py (asistente), pey_webhook.py…
infra/     stack de AWS CDK
cobrito/   app de Shopify: extensión de la página de gracias y botón para la tienda
scripts/   capa de dependencias, captura de llaves, catálogo de demostración
```

## Despliegue

```bash
python3 -m venv .venv && .venv/bin/pip install -r infra/requirements.txt -r backend/requirements.txt
scripts/build_layer.sh
cd infra && cdk deploy
.venv/bin/python scripts/set_secrets.py   # las llaves se capturan sin mostrarse y se guardan en Secrets Manager
.venv/bin/python scripts/seed_super.py    # catálogo de súper de demostración, todo a $0.01
.venv/bin/python scripts/seed_super.py --shop=otra-tienda.myshopify.com --catalogo=cafe   # menú de la cafetería de demostración
cd cobrito && shopify app deploy
```

Después, en el portal de pey registra el webhook `https://<api>/webhooks/pey/<tienda>.myshopify.com`. La URL exacta aparece en el panel de Cobrito.

## Pruebas

```bash
cd backend && TABLE_NAME=x AWS_DEFAULT_REGION=us-east-1 ../.venv/bin/python -m pytest -q tests
```

Las pruebas cubren la lista compartida, el pago parejo y por persona, una lista por tienda, el bloqueo de la lista mientras se paga, el pedido automático al pagar todos, "lo de siempre", la cancelación y las herramientas del asistente.

## Otros componentes del repositorio

El proyecto reutiliza piezas construidas antes durante el hackatón: pedidos en grupo sin asistente (`/grupo/<tienda>`), cobro CoDi en el checkout de Shopify (página de gracias), vendedora con IA por chat web y WhatsApp, conector MCP para asistentes de IA y pago al recibir con CoDi. Ese código sigue en el repositorio, pero el producto que se presenta es **la lista del súper de la casa**.

Proyecto para el Hackatón México 2026.
