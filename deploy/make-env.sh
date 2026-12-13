#!/usr/bin/env bash
# Creates deploy/.env with fresh random secrets (chmod 600). Usage: ./make-env.sh <public IP>
set -euo pipefail
cd "$(dirname "$0")"
IP="${1:?usage: ./make-env.sh <public IPv4>}"
[[ "$IP" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "not an IPv4: $IP"; exit 1; }
[ -e .env ] && { echo ".env already exists - not overwriting"; exit 1; }
D="${IP//./-}"
r() { openssl rand -hex "${1:-24}"; }
umask 077
cat > .env <<ENV
APP_HOST=app.$D.sslip.io
N8N_HOST=n8n.$D.sslip.io
GHCR_OWNER=zdravka-paneva
APP_VERSION=latest
BACKUP_DIR=/opt/fcd/backups
POSTGRES_PASSWORD=$(r)
N8N_DB_PASSWORD=$(r)
FCD_N8N_PASSWORD=$(r)
FCD_APP_PASSWORD=$(r)
FCD_READONLY_PASSWORD=$(r)
FCD_MEMORY_PASSWORD=$(r)
N8N_ENCRYPTION_KEY=$(r 32)
N8N_WEBHOOK_SECRET=$(r)
ENV
chmod 600 .env
echo "OK: .env created (chmod 600)"
echo "App: https://app.$D.sslip.io   n8n: https://n8n.$D.sslip.io"
