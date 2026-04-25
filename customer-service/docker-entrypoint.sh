#!/usr/bin/env bash
# Common entrypoint: optional seed, then exec the CMD.
set -e

if [[ "${SEED_ON_STARTUP:-false}" == "true" && -d "/app/seed" && -f "/app/seed/seed.py" ]]; then
  echo "[entrypoint] running seed for ${SERVICE_NAME:-service} (dataset: ${OFD_DATASET_DIR:-unset})"
  python -m seed.seed || echo "[entrypoint] seed step skipped/failed (continuing)"
fi

exec "$@"
