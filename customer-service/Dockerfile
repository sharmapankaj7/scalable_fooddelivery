# syntax=docker/dockerfile:1.6
FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# system deps for psycopg2 + healthcheck (curl)
RUN apt-get update \
 && apt-get install -y --no-install-recommends gcc libpq-dev curl \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY app ./app
COPY seed ./seed
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# non-root user
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER appuser

ENV PORT=8001 \
    SERVICE_NAME=customer-service \
    SEED_ON_STARTUP=true
EXPOSE 8001
HEALTHCHECK --interval=15s --timeout=3s --retries=5 --start-period=10s \
  CMD curl -fsS http://localhost:${PORT}/health || exit 1

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
