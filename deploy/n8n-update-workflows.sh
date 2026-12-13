#!/usr/bin/env bash
# Re-imports and re-publishes the 8 workflows from ../n8n (after `git pull`). Credentials are kept.
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
OWNER_EMAIL="$(docker compose exec -T db psql -U postgres -d freshcare -tAc "select customer_email from deliveries where delivery_number='FB-30411'")"
export OWNER_EMAIL WF_ONLY=1
TMP="$(mktemp -d)"; chmod 700 "$TMP"
trap 'rm -rf "$TMP"; docker compose exec -T -u root n8n rm -rf /tmp/fcd-import >/dev/null 2>&1 || true' EXIT
python3 n8n_bootstrap.py "$TMP" ../n8n
docker compose exec -T n8n mkdir -p /tmp/fcd-import
docker compose cp "$TMP/." n8n:/tmp/fcd-import/ >/dev/null
docker compose exec -T -u root n8n chown -R node:node /tmp/fcd-import
docker compose exec -T n8n n8n import:workflow --separate --input=/tmp/fcd-import/wf 2>&1 | grep -E "Success|rror"
for id in fcdWf9Errors0000 fcdWf3Approval00 fcdWf2Intake0000 fcdWf4Track00000 fcdWf5StaffSend0 fcdWf6Assistant0 fcdWf7Report0000; do
  docker compose exec -T n8n n8n publish:workflow --id="$id" >/dev/null 2>&1 && echo "published $id"
done
docker compose restart n8n >/dev/null
for i in $(seq 1 30); do docker compose exec -T n8n wget -qO- http://127.0.0.1:5678/healthz >/dev/null 2>&1 && break; sleep 2; done
echo "DONE: workflows updated and published."
