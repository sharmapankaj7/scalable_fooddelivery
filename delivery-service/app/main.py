from fastapi import FastAPI
from .db import init_db
from .errors import register_error_handlers
from .logging_config import configure_logging, CorrelationIdMiddleware
from .metrics import PrometheusMiddleware, metrics_endpoint
from .routers.deliveries import drivers_router, deliveries_router

SERVICE_NAME = "delivery-service"
logger = configure_logging(SERVICE_NAME)
app = FastAPI(title="Delivery Service", version="1.0.0", openapi_url="/openapi.json")
app.add_middleware(PrometheusMiddleware, service_name=SERVICE_NAME)
app.add_middleware(CorrelationIdMiddleware)
app.openapi_version = "3.0.3"
register_error_handlers(app)


@app.on_event("startup")
def _startup():
    init_db()
    # bootstrap a few default drivers if empty
    from .db import SessionLocal
    from . import models
    db = SessionLocal()
    try:
        if db.query(models.Driver).count() == 0:
            seed_drivers = [
                ("Ravi Kumar", "9000000001", "BIKE"),
                ("Suman Das", "9000000002", "BIKE"),
                ("Aman Verma", "9000000003", "SCOOTER"),
                ("Priya Iyer", "9000000004", "BIKE"),
                ("Karan Singh", "9000000005", "CAR"),
            ]
            for name, phone, vt in seed_drivers:
                db.add(models.Driver(name=name, phone=phone, vehicle_type=vt, is_active=True))
            db.commit()
            logger.info(f"bootstrapped {len(seed_drivers)} drivers")
    finally:
        db.close()
    logger.info("delivery-service started")


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "delivery-service"}


@app.get("/metrics", tags=["metrics"])
def metrics():
    return metrics_endpoint()


app.include_router(drivers_router)
app.include_router(deliveries_router)
