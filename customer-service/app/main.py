from fastapi import FastAPI
from .db import init_db
from .errors import register_error_handlers
from .logging_config import configure_logging, CorrelationIdMiddleware
from .metrics import PrometheusMiddleware, metrics_endpoint
from .routers.customers import router as customers_router, address_router

SERVICE_NAME = "customer-service"
logger = configure_logging(SERVICE_NAME)

app = FastAPI(
    title="Customer Service",
    description="CRUD for customers and addresses (OFD)",
    version="1.0.0",
    openapi_url="/openapi.json",
)
app.add_middleware(PrometheusMiddleware, service_name=SERVICE_NAME)
app.add_middleware(CorrelationIdMiddleware)
app.openapi_version = "3.0.3"
register_error_handlers(app)


@app.on_event("startup")
def _startup():
    init_db()
    logger.info("customer-service started")


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "customer-service"}


@app.get("/metrics", tags=["metrics"])
def metrics():
    return metrics_endpoint()


app.include_router(customers_router)
app.include_router(address_router)
