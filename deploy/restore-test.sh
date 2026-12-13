#!/usr/bin/env bash
# Verifies the latest freshcare backup: restores it into a throw-away database
# and compares row counts with the live database. Live data is never touched.
set -euo pipefail
cd "$(dirname "$0")"
DUMP="$(docker compose exec -T db sh -c 'ls -1t /backups/freshcare_*.dump | head -1')"
NAME="$(basename "$DUMP")"
echo "Restoring $NAME into restore_test ..."
PSQL=(docker compose exec -T db psql -U postgres -v ON_ERROR_STOP=1 -tA)
"${PSQL[@]}" -d postgres -c "drop database if exists restore_test" -c "create database restore_test"
docker compose exec -T db pg_restore -U postgres -d restore_test --no-owner --no-privileges "/backups/$NAME"
Q="select 'deliveries', count(*) from deliveries union all select 'tickets', count(*) from tickets
   union all select 'staff', count(*) from staff union all select 'kb_documents', count(*) from kb_documents
   union all select 'security_log', count(*) from security_log union all select 'error_log', count(*) from error_log"
echo "table|live|restored"
join -t'|' <("${PSQL[@]}" -d freshcare -c "$Q" | sort) <("${PSQL[@]}" -d restore_test -c "$Q" | sort)
"${PSQL[@]}" -d postgres -c "drop database restore_test"
echo "Restore test finished."
