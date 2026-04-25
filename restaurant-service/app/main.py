from fastapi import FastAPI
from .db import init_db
from .errors import register_error_handlers
from .logging_config import configure_logging, CorrelationIdMiddleware
from .metrics import PrometheusMiddleware, metrics_endpoint
from .routers.restaurants import router, menu_router, internal_router

SERVICE_NAME = "restaurant-service"
logger = configure_logging(SERVICE_NAME)

app = FastAPI(title="Restaurant & Menu Service", version="1.0.0", openapi_url="/openapi.json")
app.add_middleware(PrometheusMiddleware, service_name=SERVICE_NAME)
app.add_middleware(CorrelationIdMiddleware)
app.openapi_version = "3.0.3"
register_error_handlers(app)


@app.on_event("startup")
def _startup():
    init_db()
    logger.info("restaurant-service started")


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "restaurant-service"}


@app.get("/metrics", tags=["metrics"])
def metrics():
    return metrics_endpoint()


app.include_router(router)
app.include_router(menu_router)
app.include_router(internal_router)
