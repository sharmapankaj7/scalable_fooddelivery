#!/usr/bin/env bash
# Convenience launcher — starts all 5 services in the background.
# Logs go to ./logs/<service>.log
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/logs"

if [ ! -d "$ROOT/.venv" ]; then
  echo "Creating shared venv (Python 3 required)…"
  python3 -m venv "$ROOT/.venv"
  "$ROOT/.venv/bin/pip" install -q --upgrade pip
  "$ROOT/.venv/bin/pip" install -q "fastapi==0.115.0" "uvicorn[standard]==0.30.6" \
       "sqlalchemy==2.0.35" "pydantic[email]==2.9.2" "pydantic-settings==2.5.2" "httpx==0.27.2"
fi
source "$ROOT/.venv/bin/activate"

# Default dataset path (override with env)
export OFD_DATASET_DIR="${OFD_DATASET_DIR:-$ROOT/../../ofd_Dataset}"

declare -a SVCS=(
  "customer-service:8001"
  "restaurant-service:8002"
  "order-service:8003"
  "payment-service:8004"
  "delivery-service:8005"
)

# Seed (idempotent — skips if data exists)
for svc in customer-service restaurant-service payment-service order-service; do
  echo "Seeding $svc …"
  (cd "$ROOT/$svc" && python -m seed.seed)
done

pkill -f "uvicorn app.main" 2>/dev/null || true
sleep 1

for entry in "${SVCS[@]}"; do
  svc="${entry%:*}"; port="${entry##*:}"
  echo "Starting $svc on :$port"
  ( cd "$ROOT/$svc" && nohup uvicorn app.main:app --port "$port" > "$ROOT/logs/${svc}.log" 2>&1 & )
done
sleep 4
echo
echo "Health checks:"
for entry in "${SVCS[@]}"; do
  svc="${entry%:*}"; port="${entry##*:}"
  printf "  %-20s :%s -> %s\n" "$svc" "$port" "$(curl -s http://localhost:$port/health)"
done
echo
echo "Swagger UIs:"
for entry in "${SVCS[@]}"; do
  port="${entry##*:}"; echo "  http://localhost:$port/docs"
done
