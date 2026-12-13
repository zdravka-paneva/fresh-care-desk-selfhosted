# Fresh Care Desk – self-hosted (bonus "Пълен продукт")

Separate copy of the task-1 solution. NEVER touch the task-1 repo, Vercel project, Supabase project or the old n8n server.

EAIA exam project (FreshBox customer care). Assignment: `docs/assignment.md`. Plan (reference for all work): `docs/implementation-plan.md`. Decisions: `docs/adr/`.

## Stack
One VPS (DigitalOcean, EU) · docker compose in `deploy/`: NGINX Proxy Manager (only published ports) · Next.js standalone app (GHCR image) · n8n · Postgres 17 + pgvector · Portainer · Google Gemini · Gmail

## Hard rules
- Browser talks only to the app (`/api/*`). n8n and Postgres are never exposed; app -> n8n over the internal network with `X-Webhook-Secret`.
- Staff auth is our own: scrypt hashes in `staff`, sessions in `staff_sessions` (only sha256 of the token), httpOnly SameSite=strict cookie `fcd_session`, Origin check on every write.
- Least-privilege DB roles: `fcd_app` (app), `fcd_n8n` (data owner, used by n8n), `fcd_readonly` (assistant SQL tool), `fcd_memory` (chat memory), `n8n` (n8n's own DB). Schema: `deploy/db/init/sql/schema.sql`.
- Photos live on the `uploads` volume (`incoming/<uuid>.<ext>`), uploaded via `/api/photos` (magic bytes, 5 MB), read by staff via `/api/staff/photo`; n8n fetches it from `http://app:3000/api/internal/photo` (secret, internal only).
- Secrets only in the server `.env` (chmod 600), n8n Credentials or GitHub Secrets. Never `NEXT_PUBLIC_`. Never read `.env*` files.
- Policy (R1–R8) is decided by n8n Switch/Set/Code nodes from `deliveries` values, never by the LLM and never from customer text.
- Validate every input with zod on the server. Mobile-first UI. UI text in Bulgarian. Render AI/customer text as plain text.
- CI: actions pinned to SHAs; release = image on GHCR; deploy manually in Portainer.

## Env vars (app container)
`DATABASE_URL`, `N8N_BASE_URL`, `N8N_WEBHOOK_SECRET`, `UPLOAD_DIR`, `APP_ORIGIN` (all server-only, set by docker compose)

## API contract
POST /api/tickets (application/json)
  {name: 2..100, email: email ≤254, delivery_number: /^FB-\d{5}$/i (uppercased), message: 5..2000,
   photo_path?: /^incoming\/[0-9a-f-]{36}\.(jpg|png|webp)$/}
  -> n8n POST {N8N_BASE_URL}/webhook/fcd-intake  header X-Webhook-Secret
  200 {ok:true, ticket_number:"FCD-100001", expected_response:"до 1 работен ден"|"до 4 работни часа"|"до няколко минути – отговорът идва на имейла ви"}
  4xx/5xx {ok:false, code, message}
  codes: VALIDATION(400), DELIVERY_NOT_FOUND(422), RATE_LIMITED(429), INTERNAL(500), TIMEOUT(504: n8n did not answer in 55 s – the ticket may still be saved)
  Browser-only code (no HTTP call possible): NETWORK

POST /api/track (application/json) {ticket_number: /^FCD-\d{6}$/, email}
  -> n8n POST /webhook/fcd-track
  200 {ok:true, ticket:{ticket_number, created_at, status, status_label, reply: string|null}}
  404 {ok:false, code:"NOT_FOUND"} (same for wrong email – no enumeration)

POST /api/staff/send (application/json, staff session cookie) {ticket_id: uuid, reply: 10..3000}
  -> n8n POST /webhook/fcd-send {ticket_id, reply, staff_user_id}
  200 {ok:true, status:"Approved & sent"}   codes: UNAUTHORIZED(401), FORBIDDEN(403), VALIDATION, CONFLICT(409), INTERNAL

POST /api/staff/assistant (manager session cookie) {session_id: uuid v4, message: 1..2000}
  -> n8n POST /webhook/fcd-assistant {session_id, message, staff_user_id}
  200 {ok:true, reply: string, blocked: boolean}   codes: UNAUTHORIZED, FORBIDDEN (not manager), VALIDATION, INTERNAL

## Enums (DB CHECK = prompts = n8n = lib/shared.ts)
status: New | Auto-answered | Waiting for approval | Approved & sent | Rejected | Manual review | Closed
department: Quality & missing items | Delivery | Subscription & account | Billing & payments | Other
sentiment: Positive | Neutral | Negative
urgency: Low | Medium | High
rule_applied: R2 | R3 | R4 | R5 | R6 | R7 | R8 | INJ | ERR
staff.role: agent | manager

## Repo layout
app/ (UI + app/api/*) · lib/ · deploy/ (compose, cloud-init, DB init, backup) · n8n/ · prompts/ · docs/ (+ adr/) · scripts/ · test-data/
