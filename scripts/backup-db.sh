#!/bin/sh
set -eu

mkdir -p backups
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
docker compose --env-file .env.production -f compose.prod.yaml exec -T mysql \
  sh -c 'exec mysqldump --single-transaction --routines --triggers -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  | gzip > "backups/tounbot-${timestamp}.sql.gz"

echo "Created backups/tounbot-${timestamp}.sql.gz"
