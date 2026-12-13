#!/usr/bin/env bash
# Creates/updates a staff account. The password is typed (hidden), never stored in shell history.
# Usage: ./create-staff.sh <email> "<full name>" <agent|manager>
set -euo pipefail
cd "$(dirname "$0")"
[ $# -eq 3 ] || { echo 'usage: ./create-staff.sh <email> "<full name>" <agent|manager>'; exit 1; }
PW_DB="$(grep '^FCD_N8N_PASSWORD=' .env | cut -d= -f2-)"
read -rsp "Password for $1 (min 12 chars): " STAFF_PASSWORD; echo
docker compose exec -T -e STAFF_PASSWORD="$STAFF_PASSWORD" \
  -e DATABASE_URL_ADMIN="postgres://fcd_n8n:${PW_DB}@db:5432/freshcare" \
  app node scripts/create-staff.mjs "$1" "$2" "$3"
