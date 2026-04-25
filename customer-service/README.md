# Customer Service

Owns: `customers`, `addresses`.

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m seed.seed
uvicorn app.main:app --port 8001 --reload
```

OpenAPI: http://localhost:8001/openapi.json — Swagger UI: http://localhost:8001/docs

## Endpoints (v1)

| Method | Path | Notes |
|--------|------|-------|
| POST   | `/v1/customers` | create |
| GET    | `/v1/customers?page=&size=&name=&email=` | paginated list |
| GET    | `/v1/customers/{id}` | |
| PUT    | `/v1/customers/{id}` | |
| DELETE | `/v1/customers/{id}` | |
| POST   | `/v1/customers/{id}/addresses` | |
| GET    | `/v1/customers/{id}/addresses?city=` | |
| GET/PUT/DELETE | `/v1/addresses/{id}` | |
| GET    | `/health` | health check |

## Env

- `DATABASE_URL` — default `sqlite:///./customer.db`
- `OFD_DATASET_DIR` — default `<repo>/ofd_Dataset`
