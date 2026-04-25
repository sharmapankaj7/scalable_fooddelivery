"""HTTP client with timeout, retries-with-jitter, correlation-id propagation."""
import logging
import random
import time
from typing import Optional
import httpx
from .config import settings
from .errors import correlation_id_ctx, AppError

log = logging.getLogger("http")


def _headers(extra: Optional[dict] = None) -> dict:
    h = {"X-Correlation-Id": correlation_id_ctx.get()}
    if extra: h.update(extra)
    return h


def _request(method: str, url: str, *, json=None, headers=None, timeout=None):
    timeout = timeout or settings.HTTP_TIMEOUT_SECONDS
    last_err = None
    for attempt in range(settings.HTTP_MAX_RETRIES + 1):
        try:
            with httpx.Client(timeout=timeout) as client:
                r = client.request(method, url, json=json, headers=_headers(headers))
            if r.status_code >= 500:
                raise httpx.HTTPStatusError(f"{r.status_code}", request=r.request, response=r)
            return r
        except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.ConnectError) as e:
            last_err = e
            if attempt == settings.HTTP_MAX_RETRIES:
                break
            backoff = (2 ** attempt) * 0.2 + random.uniform(0, 0.2)
            log.warning(f"retry {method} {url} attempt={attempt+1} backoff={backoff:.2f}s err={e!r}")
            time.sleep(backoff)
    raise AppError("UPSTREAM_UNAVAILABLE", f"Upstream call failed: {url} ({last_err})", 502)


def get(url: str, **kw): return _request("GET", url, **kw)
def post(url: str, **kw): return _request("POST", url, **kw)
