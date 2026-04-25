"""Prometheus metrics — RED signals + business counters/histograms."""
import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests",
    ["service", "method", "path", "status"],
)
ERRORS = Counter(
    "http_request_errors_total", "Total HTTP error responses (>=400)",
    ["service", "method", "path", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request latency seconds",
    ["service", "method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)

# ---- Business metrics (used selectively per service) ----
ORDERS_PLACED = Counter("orders_placed_total", "Orders successfully placed", ["status"])
PAYMENTS_TOTAL = Counter("payments_total", "Payment attempts", ["method", "status"])
PAYMENTS_FAILED = Counter("payments_failed_total", "Failed payments", ["method"])
DELIVERY_ASSIGN_LATENCY = Histogram(
    "delivery_assignment_latency_ms", "Driver assignment latency (ms)",
    buckets=(5, 10, 25, 50, 100, 250, 500, 1000, 2500),
)


def _route_template(request):
    """Use route template (e.g. /v1/orders/{order_id}) instead of concrete path."""
    route = request.scope.get("route")
    return getattr(route, "path", request.url.path)


class PrometheusMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, service_name: str):
        super().__init__(app)
        self.service = service_name

    async def dispatch(self, request, call_next):
        start = time.time()
        try:
            response = await call_next(request)
        except Exception:
            path = _route_template(request)
            ERRORS.labels(self.service, request.method, path, "500").inc()
            REQUESTS.labels(self.service, request.method, path, "500").inc()
            raise
        path = _route_template(request)
        elapsed = time.time() - start
        status = str(response.status_code)
        REQUESTS.labels(self.service, request.method, path, status).inc()
        LATENCY.labels(self.service, request.method, path).observe(elapsed)
        if response.status_code >= 400:
            ERRORS.labels(self.service, request.method, path, status).inc()
        return response


def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
