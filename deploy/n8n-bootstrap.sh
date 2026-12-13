#!/usr/bin/env bash
# One-shot n8n setup: imports the 6 credentials and 8 workflows, publishes them,
# loads the knowledge base (WF-1). Secrets are typed hidden or read from .env;
# the temp files are deleted at the end. Run once, after the n8n owner account exists.
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
read -rp  "Your e-mail (approver / manager / alerts / test customer): " OWNER_EMAIL
read -rsp "Gemini API key (hidden): " GEMINI_API_KEY; echo
read -rp  "Gmail OAuth Client ID: " GMAIL_CLIENT_ID
read -rsp "Gmail OAuth Client secret (hidden): " GMAIL_CLIENT_SECRET; echo
export OWNER_EMAIL GEMINI_API_KEY GMAIL_CLIENT_ID GMAIL_CLIENT_SECRET
TMP="$(mktemp -d)"; chmod 700 "$TMP"
cleanup() { rm -rf "$TMP"; docker compose exec -T -u root n8n rm -rf /tmp/fcd-import >/dev/null 2>&1 || true; }
trap cleanup EXIT
python3 n8n_bootstrap.py "$TMP" ../n8n
docker compose exec -T n8n mkdir -p /tmp/fcd-import
docker compose cp "$TMP/." n8n:/tmp/fcd-import/ >/dev/null
docker compose exec -T -u root n8n chown -R node:node /tmp/fcd-import
docker compose exec -T n8n n8n import:credentials --input=/tmp/fcd-import/creds.json
docker compose exec -T n8n n8n import:workflow --separate --input=/tmp/fcd-import/wf
for id in fcdWf9Errors0000 fcdWf3Approval00 fcdWf2Intake0000 fcdWf4Track00000 fcdWf5StaffSend0 fcdWf6Assistant0 fcdWf7Report0000; do
  docker compose exec -T n8n n8n publish:workflow --id="$id" | tail -1
done
# Test customers FB-30411 / FB-30412 get replies at the owner's e-mail (as in task 1)
docker compose exec -T db psql -U postgres -d freshcare -v ON_ERROR_STOP=1 -q \
  -c "update deliveries set customer_email = '${OWNER_EMAIL//\'/}' where delivery_number in ('FB-30411','FB-30412')"
docker compose restart n8n >/dev/null
echo "Waiting for n8n ..."; for i in $(seq 1 30); do docker compose exec -T n8n wget -qO- http://127.0.0.1:5678/healthz >/dev/null 2>&1 && break; sleep 2; done
echo "Loading the knowledge base (WF-1) ..."
docker compose exec -T -e N8N_RUNNERS_BROKER_PORT=5681 n8n n8n execute --id=fcdWf1KbIngest00 >/dev/null 2>&1 && echo "WF-1 ok" || echo "WF-1 failed - run it once from the n8n UI"
docker compose exec -T db psql -U postgres -d freshcare -tAc "select 'kb_documents: '||count(*) from kb_documents"
echo "DONE. Last manual step: n8n -> Credentials -> 'FCD Gmail' -> Sign in with Google."
