# Payment Service

Owns: `payments`, `idempotency_keys`.

## Run
```bash
pip install -r requirements.txt
python -m seed.seed
uvicorn app.main:app --port 8004 --reload
```

## Endpoints
- `POST /v1/payments/charge` — **`Idempotency-Key` header required**. Replays return same payload.
  - COD ⇒ `status=PENDING`; CARD/UPI/WALLET ⇒ `SUCCESS|FAILED` (force via `"simulate"` field).
- `POST /v1/payments/{id}/capture`
- `POST /v1/payments/{id}/refund`
- `GET  /v1/payments?order_id=&status_filter=&method=&page=&size=`
- `GET  /v1/payments/{id}`

### Idempotency contract
Same `Idempotency-Key` + same body ⇒ same stored response. Same key + different body ⇒ **409 IDEMPOTENCY_MISMATCH**.
