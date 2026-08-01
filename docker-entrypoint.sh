#!/bin/sh
set -eu

alembic upgrade head
python -m backend.provision_admin

exec gunicorn \
  --config /app/gunicorn.conf.py \
  --bind "0.0.0.0:${FLASK_PORT:-5000}" \
  --workers "${GUNICORN_WORKERS:-2}" \
  --threads "${GUNICORN_THREADS:-4}" \
  --timeout "${GUNICORN_TIMEOUT:-120}" \
  --access-logfile - \
  --error-logfile - \
  "backend.main:create_app()"
