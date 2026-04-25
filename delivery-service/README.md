# Delivery Service

Owns: `drivers`, `deliveries`. Bootstraps 5 sample drivers on first start (CSVs do not include drivers).

## Run
```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8005 --reload
```

## Endpoints
- `POST /v1/drivers`, `GET /v1/drivers?is_active=&vehicle_type=`, `GET /v1/drivers/{id}`
- `POST /v1/deliveries/assign` — idempotent by `order_id`
- `GET  /v1/deliveries?status_filter=&driver_id=`
- `GET  /v1/deliveries/{id}`, `GET /v1/deliveries/by-order/{order_id}`
- `PATCH /v1/deliveries/{id}/status` — ASSIGNED → PICKED → DELIVERED (or CANCELLED)
