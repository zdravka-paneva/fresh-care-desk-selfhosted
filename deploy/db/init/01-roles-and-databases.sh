#!/bin/bash
# Runs once, on the first start of an empty Postgres volume. Passwords come from the container env (.env on the server).
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres \
  -v n8n_pw="$N8N_DB_PASSWORD" -v fcd_n8n_pw="$FCD_N8N_PASSWORD" -v app_pw="$FCD_APP_PASSWORD" \
  -v ro_pw="$FCD_READONLY_PASSWORD" -v mem_pw="$FCD_MEMORY_PASSWORD" <<'SQL'
create role n8n login password :'n8n_pw';
create database n8n owner n8n;
create role fcd_n8n login password :'fcd_n8n_pw';
create role fcd_app login password :'app_pw';
create role fcd_readonly login password :'ro_pw' noinherit;
create role fcd_memory login password :'mem_pw' noinherit;
create database freshcare owner postgres;
revoke all on database freshcare from public;
grant connect on database freshcare to fcd_n8n, fcd_app, fcd_readonly, fcd_memory;
revoke all on database n8n from public;
SQL
psql -v ON_ERROR_STOP=1 --username postgres --dbname freshcare -f /docker-entrypoint-initdb.d/sql/schema.sql
