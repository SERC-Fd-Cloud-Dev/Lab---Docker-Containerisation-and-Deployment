#!/bin/sh
# A failed migration prevents the HTTP listener from starting.
set -eu
python -m alembic upgrade head
exec python -m uvicorn app.main:create_app --factory \
    --host 0.0.0.0 --port "${PORT:-8000}" --log-level "${LOG_LEVEL:-info}"
