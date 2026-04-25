# Order Service

Orchestrates the **place-order workflow** across Customer, Restaurant, Payment, and Delivery services.

## Run
```bash
pip install -r requirements.txt
python -m seed.seed
uvicorn app.main:app --port 8003 --reload
```

## Env

| Var | Default |
|-----|---------|
| `CUSTOMER_SERVICE_URL`   | `http://localhost:8001` |
| `RESTAURANT_SERVICE_URL` | `http://localhost:8002` |
| `PAYMENT_SERVICE_URL`    | `http://localhost:8004` |
| `DELIVERY_SERVICE_URL`   | `http://localhost:8005` |
| `HTTP_TIMEOUT_SECONDS`   | `3` |
| `HTTP_MAX_RETRIES`       | `2` |
| `TAX_RATE`               | `0.05` |
| `DELIVERY_FEE`           | `30` |
| `MAX_ITEMS_PER_ORDER`    | `20` |
| `MAX_QTY_PER_ITEM`       | `5` |

## Endpoints
- `POST /v1/orders` — supports `Idempotency-Key` header
- `GET  /v1/orders?customer_id=&restaurant_id=&order_status=&page=&size=`
- `GET  /v1/orders/{id}`
- `POST /v1/orders/{id}/cancel` — refunds payment if applicable

## Business rules enforced
- Restaurant must be open (`is_open=true`)
- Every item must be available
- ≤ 20 items per order, ≤ 5 quantity per item
- Delivery address city == restaurant city
- Total = `Σ(price × qty) + 5% tax + ₹30 delivery fee`
- COD ⇒ `payment_status=PENDING`, order still confirmed; CARD/UPI/WALLET ⇒ SUCCESS or order CANCELLED on FAILED

## Resilience
- 3 s timeout, 2 retries with exponential backoff + jitter
- All upstream calls propagate `X-Correlation-Id`
- Payment idempotency key derived from `order-{order_id}-{client-key}`
