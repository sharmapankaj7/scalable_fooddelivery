# Restaurant & Menu Service

Owns: `restaurants`, `menu_items`. Used by Order Service to validate items/prices/availability.

## Run
```bash
pip install -r requirements.txt
python -m seed.seed
uvicorn app.main:app --port 8002 --reload
```
Docs: http://localhost:8002/docs

## Endpoints (v1)
- `GET /v1/restaurants?city=&cuisine=&is_open=&name=`
- CRUD `/v1/restaurants/{id}`
- `GET /v1/restaurants/{id}/menu?category=&is_available=`
- `POST /v1/restaurants/{id}/menu`
- CRUD `/v1/menu-items/{id}` (PATCH for price/availability)
- **Internal**: `POST /v1/internal/validate-items` — used by Order Service
