from fastapi import FastAPI
from .db import init_db
from .errors import register_error_handlers
from .logging_config import configure_logging, CorrelationIdMiddleware
from .metrics import PrometheusMiddleware, metrics_endpoint
from .routers.orders import router

SERVICE_NAME = "order-service"
logger = configure_logging(SERVICE_NAME)
app = FastAPI(title="Order Service", version="1.0.0", openapi_url="/openapi.json",
              description="Orchestrates orders across Customer/Restaurant/Payment/Delivery")
app.add_middleware(PrometheusMiddleware, service_name=SERVICE_NAME)
app.add_middleware(CorrelationIdMiddleware)
app.openapi_version = "3.0.3"
register_error_handlers(app)


@app.on_event("startup")
def _startup():
    init_db(); logger.info("order-service started")


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "order-service"}


@app.get("/metrics", tags=["metrics"])
def metrics():
    return metrics_endpoint()


app.include_router(router)
