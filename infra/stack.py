"""Infraestructura completa del proyecto, desplegada con AWS CDK.

API Gateway (HTTP API) -> Lambdas en Python -> DynamoDB / Secrets Manager.
"""
from pathlib import Path

from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigatewayv2 as apigw,
    aws_apigatewayv2_integrations as integrations,
    aws_dynamodb as dynamodb,
    aws_lambda as lambda_,
    aws_logs as logs,
    aws_secretsmanager as secretsmanager,
)
from constructs import Construct

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
LAYER_DIR = ROOT / "build" / "layer"


class CodiShopStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # --- Datos -----------------------------------------------------------
        table = dynamodb.Table(
            self,
            "Table",
            partition_key=dynamodb.Attribute(name="pk", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="sk", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True
            ),
            removal_policy=RemovalPolicy.RETAIN,
        )

        # Un solo secreto JSON con todas las llaves; se llena con scripts/set_secrets.py
        secret = secretsmanager.Secret(
            self,
            "AppSecrets",
            description="Llaves de Shopify, pey, Anthropic, WhatsApp y Twilio para el proyecto CoDi + Shopify",
        )

        # --- Código ----------------------------------------------------------
        deps_layer = lambda_.LayerVersion(
            self,
            "DepsLayer",
            code=lambda_.Code.from_asset(str(LAYER_DIR)),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
            compatible_architectures=[lambda_.Architecture.ARM_64],
            description="Dependencias de Python (anthropic, PyJWT)",
        )
        code = lambda_.Code.from_asset(
            str(BACKEND_DIR),
            exclude=["tests", "tests/*", "**/__pycache__", "*.pyc", "requirements*.txt", ".venv"],
        )

        common_env = {
            "TABLE_NAME": table.table_name,
            "SECRET_ARN": secret.secret_arn,
            "POWERTOOLS_SERVICE_NAME": "codi-shop",
        }

        def make_fn(name: str, handler: str, timeout: int = 15, memory: int = 512) -> lambda_.Function:
            fn = lambda_.Function(
                self,
                name,
                runtime=lambda_.Runtime.PYTHON_3_12,
                architecture=lambda_.Architecture.ARM_64,
                handler=handler,
                code=code,
                layers=[deps_layer],
                timeout=Duration.seconds(timeout),
                memory_size=memory,
                environment=dict(common_env),
                log_group=logs.LogGroup(
                    self,
                    f"{name}Logs",
                    retention=logs.RetentionDays.TWO_WEEKS,
                    removal_policy=RemovalPolicy.DESTROY,
                ),
            )
            table.grant_read_write_data(fn)
            secret.grant_read(fn)
            return fn

        admin_fn = make_fn("AdminFn", "app.handlers.admin.handler")
        checkout_fn = make_fn("CheckoutFn", "app.handlers.checkout.handler", timeout=20)
        shopify_webhooks_fn = make_fn("ShopifyWebhooksFn", "app.handlers.shopify_webhooks.handler")
        pey_webhook_fn = make_fn("PeyWebhookFn", "app.handlers.pey_webhook.handler", timeout=25)
        agent_worker_fn = make_fn("AgentWorkerFn", "app.handlers.agent_worker.handler", timeout=180, memory=1024)
        whatsapp_fn = make_fn("WhatsAppWebhookFn", "app.handlers.whatsapp_webhook.handler")
        mcp_fn = make_fn("McpFn", "app.handlers.mcp.handler", timeout=29)
        chat_fn = make_fn("WebChatFn", "app.handlers.web_chat.handler", timeout=20)
        door_fn = make_fn("DoorFn", "app.handlers.door.handler", timeout=25)
        group_fn = make_fn("GroupFn", "app.handlers.group.handler", timeout=29)
        casa_fn = make_fn("CasaFn", "app.handlers.casa.handler", timeout=29)
        casa_worker_fn = make_fn("CasaWorkerFn", "app.handlers.casa_worker.handler", timeout=120, memory=1024)

        # El webhook de WhatsApp responde rápido y delega al agente de forma asíncrona.
        whatsapp_fn.add_environment("AGENT_WORKER_FN", agent_worker_fn.function_name)
        agent_worker_fn.grant_invoke(whatsapp_fn)
        chat_fn.add_environment("AGENT_WORKER_FN", agent_worker_fn.function_name)
        agent_worker_fn.grant_invoke(chat_fn)

        # La app de la casa responde rápido y el asistente (Claude) contesta de forma asíncrona.
        casa_fn.add_environment("CASA_WORKER_FN", casa_worker_fn.function_name)
        casa_worker_fn.grant_invoke(casa_fn)

        # --- API -------------------------------------------------------------
        api = apigw.HttpApi(
            self,
            "HttpApi",
            api_name="codi-shop",
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=["*"],
                allow_headers=["authorization", "content-type"],
                allow_methods=[apigw.CorsHttpMethod.GET, apigw.CorsHttpMethod.POST, apigw.CorsHttpMethod.OPTIONS],
                max_age=Duration.hours(1),
            ),
        )

        def route(path: str, methods: list, fn: lambda_.Function) -> None:
            api.add_routes(
                path=path,
                methods=methods,
                integration=integrations.HttpLambdaIntegration(f"{fn.node.id}-{path}", fn),
            )

        G, P = apigw.HttpMethod.GET, apigw.HttpMethod.POST

        route("/app", [G], admin_fn)
        route("/privacy", [G], admin_fn)
        route("/", [G], admin_fn)
        route("/live/{shop}", [G], admin_fn)
        route("/api/admin/{proxy+}", [G, P], admin_fn)
        route("/api/live/{shop}", [G], admin_fn)
        route("/api/checkout/{proxy+}", [G, P], checkout_fn)
        route("/webhooks/shopify", [P], shopify_webhooks_fn)
        route("/webhooks/pey/{shop}", [P], pey_webhook_fn)
        route("/webhooks/whatsapp", [G, P], whatsapp_fn)
        route("/webhooks/twilio", [P], whatsapp_fn)
        route("/mcp/{shop}", [G, P], mcp_fn)
        route("/mcp", [G, P], mcp_fn)
        # Pago al recibir: pantalla del repartidor y etiqueta del paquete
        route("/entrega/{token}", [G], door_fn)
        route("/entrega/{token}/etiqueta", [G], door_fn)
        route("/api/entrega/{token}", [G], door_fn)
        route("/api/entrega/{token}/{action}", [P], door_fn)
        # Pedido en grupo: página de la tienda y página de cada grupo
        route("/grupo/{shop}", [G], group_fn)
        route("/api/grupo/{shop}", [G, P], group_fn)
        route("/g/{gid}", [G], group_fn)
        route("/api/g/{gid}", [G], group_fn)
        route("/api/g/{gid}/{action}", [P], group_fn)
        # La lista del súper de la casa: página de la tienda y app de cada casa
        route("/super", [G], casa_fn)
        route("/api/super", [G], casa_fn)
        route("/super/{shop}", [G], casa_fn)
        route("/t/{shop}", [G], casa_fn)  # link corto de la tienda
        route("/api/super/{shop}", [G, P], casa_fn)
        route("/c/{cid}", [G], casa_fn)
        route("/api/c/{cid}", [G], casa_fn)
        route("/api/c/{cid}/{action}", [P], casa_fn)
        route("/chat", [G], chat_fn)
        route("/chat/{shop}", [G], chat_fn)
        route("/api/chat/{shop}", [G, P], chat_fn)

        for fn in (admin_fn, checkout_fn, pey_webhook_fn, mcp_fn, agent_worker_fn, chat_fn, door_fn, group_fn, casa_fn, casa_worker_fn):
            fn.add_environment("PUBLIC_BASE_URL", api.api_endpoint)

        # Dominio corto opcional (cdk.json -> context.share_url): solo cambia los links que se comparten.
        share_url = self.node.try_get_context("share_url")
        if share_url:
            for fn in (admin_fn, casa_fn):
                fn.add_environment("SHARE_BASE_URL", share_url)

        CfnOutput(self, "ApiUrl", value=api.api_endpoint)
        CfnOutput(self, "SecretArn", value=secret.secret_arn)
        CfnOutput(self, "TableName", value=table.table_name)
