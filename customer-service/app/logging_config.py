"""Structured JSON logging + correlation-id middleware."""
import json
import logging
import sys
import time
import uuid
import re
from starlette.middleware.base import BaseHTTPMiddleware
from .errors import correlation_id_ctx

EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]{1,2})[A-Za-z0-9._%+-]*@")
PHONE_RE = re.compile(r"\b(\d{2})\d{6,}(\d{2})\b")


def _mask(text: str) -> str:
    text = EMAIL_RE.sub(r"\1***@", text)
    text = PHONE_RE.sub(r"\1******\2", text)
    return text


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "msg": _mask(record.getMessage()),
            "correlationId": getattr(record, "correlationId", correlation_id_ctx.get()),
        }
        for k in ("path", "method", "status", "latency_ms"):
            if hasattr(record, k):
                payload[k] = getattr(record, k)
        return json.dumps(payload)


def configure_logging(service_name: str = "service"):
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    return logging.getLogger(service_name)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        cid = request.headers.get("X-Correlation-Id") or str(uuid.uuid4())
        token = correlation_id_ctx.set(cid)
        start = time.time()
        try:
            response = await call_next(request)
        finally:
            latency = int((time.time() - start) * 1000)
            log = logging.getLogger("access")
            log.info(
                "request",
                extra={
                    "correlationId": cid,
                    "path": request.url.path,
                    "method": request.method,
                    "latency_ms": latency,
                },
            )
            correlation_id_ctx.reset(token)
        response.headers["X-Correlation-Id"] = cid
        return response
