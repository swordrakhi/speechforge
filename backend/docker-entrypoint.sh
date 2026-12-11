#!/bin/sh
set -e

# Apply database migrations (idempotent). Set RUN_MIGRATIONS=0 to skip, e.g. for extra replicas.
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  alembic upgrade head
fi

# One worker per task by default: scale with more tasks/containers. Each worker
# loads the model once (~60 MB resident) and pins torch to SCORER_THREADS threads.
exec uvicorn app.main:app \
  --host 0.0.0.0 --port "${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-1}" \
  --proxy-headers --forwarded-allow-ips="*" \
  --ws-ping-interval 20 --ws-ping-timeout 20
