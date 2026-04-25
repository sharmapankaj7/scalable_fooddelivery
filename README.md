# Online Food Delivery — Microservices

This repo (will be split into per-service repos by group members later) contains 5 microservices that implement the Online Food Delivery domain following the **database-per-service** pattern.

## Services

| # | Service | Port | Database | Domain Tables |
|---|--------|------|----------|---------------|
| 1 | `customer-service`   | 8001 | `customer.db`   | customers, addresses |
| 2 | `restaurant-service` | 8002 | `restaurant.db` | restaurants, menu_items |
| 3 | `order-service`      | 8003 | `order.db`      | orders, order_items |
| 4 | `payment-service`    | 8004 | `payment.db`    | payments, idempotency_keys |
| 5 | `delivery-service`   | 8005 | `delivery.db`   | drivers, deliveries |

Each service:
- Exposes versioned REST API under `/v1/...`
- Auto-publishes **OpenAPI 3.0** at `/openapi.json` and Swagger UI at `/docs`
- Has its own DB (SQLite locally, Postgres-ready via `DATABASE_URL` env var)
- Returns standardised errors `{code, message, correlationId}`
- Emits **structured JSON logs** with correlation id propagation
- Supports **pagination + filters** on list endpoints
- Has a `seed/seed.py` that imports the provided OFD CSVs

## Quick start (one service)

```bash
cd customer-service
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m seed.seed                # load CSV data
uvicorn app.main:app --port 8001 --reload
# → open http://localhost:8001/docs
```

Repeat for each service on its respective port.

## Architecture

See [`docs/architecture.md`](docs/architecture.md), [`docs/er-diagrams.md`](docs/er-diagrams.md), and [`docs/context-map.md`](docs/context-map.md).

## Place-Order workflow

```
Client ──POST /v1/orders (Idempotency-Key)──▶ Order Service
                                              │
                                              ├─▶ Restaurant Service  (validate is_open, items, prices)
                                              ├─▶ Payment Service     (POST /charge with Idempotency-Key)
                                              └─▶ Delivery Service    (POST /deliveries/assign)
```

Resilience: 3s timeout, 2 retries with exponential backoff + jitter on each outbound call.
