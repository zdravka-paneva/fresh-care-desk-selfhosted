#!/usr/bin/env bash
# Nightly DB backup: pg_dump (custom format) of both databases into /opt/fcd/backups.
# Cron (as deploy):  15 3 * * *  /opt/fcd/app/deploy/backup.sh >> /opt/fcd/backups/backup.log 2>&1
set -euo pipefail
cd "$(dirname "$0")"
KEEP_DAYS="${KEEP_DAYS:-14}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
for DB in freshcare n8n; do
  docker compose exec -T db sh -c "umask 077 && pg_dump -U postgres -d '$DB' -Fc -f '/backups/${DB}_${TS}.dump'"   # dumps hold customer PII: mode 600
  docker compose exec -T db pg_restore -l "/backups/${DB}_${TS}.dump" > /dev/null   # archive is readable
  echo "$(date -u +%FT%TZ) ok ${DB}_${TS}.dump"
done
docker compose exec -T db find /backups -name '*.dump' -mtime "+${KEEP_DAYS}" -delete
