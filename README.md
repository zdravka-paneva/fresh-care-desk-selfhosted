# Fresh Care Desk – собствен сървър (бонус „Пълен продукт“)

Клиентът на FreshBox пише от телефона си (име, имейл, номер на доставка, съобщение, по желание снимка) и веднага получава номер на запитване. n8n проверява доставката, разпознава отдела, настроението и спешността с AI, прилага детерминистично правилата R1–R8 от данните в базата и съставя отговор само от наръчника (RAG). Простите случаи се отговарят автоматично по имейл, останалите чакат одобрение от човек (Gmail), а екипът ги вижда на живо в табло.

- **Live (HTTPS, собствен сървър):** https://app.165-227-235-183.sslip.io · служители: `/staff` · n8n: https://n8n.165-227-235-183.sslip.io (тестови акаунти – в имейла за предаване, не в репото)
- Това е отделно копие на решението на задача 1 (https://github.com/zdravka-paneva/fresh-care-desk), пренесено изцяло на собствен VPS: без Vercel и без Supabase. Задача 1 не е променяна.
- **Условие:** [`docs/assignment.md`](docs/assignment.md) · **План:** [`docs/implementation-plan.md`](docs/implementation-plan.md) · **Решения:** [`docs/adr/`](docs/adr) · **n8n настройка:** [`docs/n8n-setup.md`](docs/n8n-setup.md) · **Тестове:** [`docs/test-results.md`](docs/test-results.md) (16/16 на живо на собствения сървър)

## Бонус „Пълен продукт“: какво и къде

| Изискване | Как е изпълнено |
|---|---|
| VPS в ЕС, Ubuntu LTS, cloud-init | DigitalOcean LON1, Ubuntu 24.04 LTS, 2 vCPU / 4 GB. Създаден с user data `#include` → [`deploy/cloud-init.fcd-bonus.yaml`](deploy/cloud-init.fcd-bonus.yaml) (шаблон: [`deploy/cloud-init.yaml`](deploy/cloud-init.yaml)) |
| Потребител `deploy`, само SSH ключ, без root | cloud-init: `deploy` (sudo, docker), `disable_root`, `ssh_pwauth: false`, `sshd_config.d/99-hardening.conf` (`PermitRootLogin no`, `PasswordAuthentication no`, `AllowUsers deploy`), fail2ban. Проверено: `ssh root@…` → `Permission denied` |
| Автоматични security обновления | `unattended-upgrades` + `20auto-upgrades` |
| DO Firewall | 80/443 за всички; 22 и 9443 само от IP-то на администратора; 81 не е отворен (SSH тунел); всичко останало е затворено. Снимка: [`docs/bonus/firewall-rules.png`](docs/bonus/firewall-rules.png) |
| Един docker compose | [`deploy/docker-compose.yml`](deploy/docker-compose.yml): NPM 2.17.1, app (GHCR), n8n 2.41.6, Postgres 17 + pgvector 0.8.7, Portainer CE 2.45.5. Портове публикува само NPM (+ Portainer 9443); `db` и `n8n` са само във вътрешната мрежа `backend`; данните са във volumes |
| Собствен вход за служители | scrypt + `staff_sessions` (sha256 на токена) + httpOnly/Secure/SameSite=strict бисквитка + Origin проверка + rate limit ([`lib/server/staff-auth.ts`](lib/server/staff-auth.ts), [`app/api/auth/`](app/api/auth)) |
| Качване на файлове на сървъра | `/api/photos` → volume `uploads` (magic bytes, 5 MB, `incoming/<uuid>.<ext>`); n8n я взима през вътрешния `/api/internal/photo` (секрет, само по вътрешната мрежа) |
| DNS + Let's Encrypt през NPM | `app.165-227-235-183.sslip.io`, `n8n.165-227-235-183.sslip.io` (без собствен домейн → sslip.io, ADR 0007), Force SSL, HTTP/2, HSTS |
| Browser → API route → n8n webhook със секрет; rate limit | Браузърът вика само `/api/*`; app → `http://n8n:5678/webhook/*` с `X-Webhook-Secret` (Header Auth в n8n); rate limit на `/api/tickets`, `/api/track`, `/api/photos`, `/api/auth/login` |
| GitHub Actions | [`ci.yml`](.github/workflows/ci.yml): PR → eslint, tsc, `npm test`, проверка на n8n JSON, build, docker build. [`release.yml`](.github/workflows/release.yml): merge в main → `ghcr.io/zdravka-paneva/fresh-care-desk-selfhosted:1.0.<run>` + `latest`. Всички actions са закачени към SHA. Без auto deploy: release се пуска в Portainer |
| Сикрети | Сървър: `deploy/.env` (генериран от [`make-env.sh`](deploy/make-env.sh) с `openssl rand`, chmod 600, в `.gitignore`). n8n: Credentials (импортирани от [`n8n-bootstrap.sh`](deploy/n8n-bootstrap.sh), въведени скрито). GitHub: само вграденият `GITHUB_TOKEN` (packages: write) |
| Backup с проверено възстановяване | [`backup.sh`](deploy/backup.sh) (cron 03:15, `pg_dump -Fc` на `freshcare` и `n8n`, 14 дни) + [`restore-test.sh`](deploy/restore-test.sh) (възстановява в отделна база и сравнява броя редове). Резултат на сървъра на 2026-12-13 след тестовете: всички таблици съвпадат (deliveries 12/12, tickets 16/16, kb_documents 10/10, error_log 13/13, security_log 1/1, staff 2/2) |

### Пускане на нова версия (release)
1. Merge в `main` → GitHub Actions публикува образ `1.0.<run>` и `latest` в GHCR.
2. Portainer (https://<IP>:9443) → Containers → `fcd-app-1` → **Recreate** с **Re-pull image**; или на сървъра: `cd /opt/fcd/app/deploy && docker compose pull app && docker compose up -d app`. Конкретна версия: `APP_VERSION=1.0.<run>` в `.env`.

### Инсталация от нулата (≈30 мин)
1. Droplet с user data `#include https://raw.githubusercontent.com/zdravka-paneva/fresh-care-desk-selfhosted/main/deploy/cloud-init.fcd-bonus.yaml`; DO Firewall както горе.
2. `ssh deploy@<IP>` → `cd /opt/fcd && git clone https://github.com/zdravka-paneva/fresh-care-desk-selfhosted app && cd app/deploy && ./make-env.sh <IP> && docker compose up -d`
3. Portainer админ (9443, setup token от `docker compose logs portainer`); NPM през `ssh -L 8181:127.0.0.1:81 deploy@<IP>` → два Proxy Host-а (app:3000, n8n:5678 + Websockets) с Let's Encrypt.
4. n8n owner → `./n8n-bootstrap.sh` (имейл, нов Gemini ключ, нов OAuth клиент) → n8n: WF-1 Execute, `FCD Gmail` → Sign in with Google.
5. `./create-staff.sh manager@example.com "…" manager` и агент; cron за `backup.sh`; `./restore-test.sh`.

## Архитектура

```
Интернет ──► DO Firewall (80/443 всички · 22, 9443 само админ IP)
  └─► NGINX Proxy Manager (единствените публикувани портове; Let's Encrypt; админ :81 само на 127.0.0.1)
        ├─ app.<IP>.sslip.io ─► app:3000 (Next.js standalone, образ от GHCR, non-root)
        │     ├─ /api/tickets, /api/track ─► http://n8n:5678/webhook/* (X-Webhook-Secret, вътрешна мрежа)
        │     ├─ /api/photos ─► volume uploads (incoming/<uuid>.<ext>)
        │     ├─ /api/auth/*, /api/staff/* ─► Postgres като fcd_app (собствени сесии, guard trigger)
        │     └─ /api/staff/send, /api/staff/assistant ─► n8n webhooks
        └─ n8n.<IP>.sslip.io ─► n8n:5678 (UI; webhook-ите искат Header Auth)
  мрежа backend (без публични портове): Postgres 17 + pgvector  ◄─ app (fcd_app) · n8n (fcd_n8n / fcd_readonly / fcd_memory / n8n)
  Portainer :9443 (само админ IP) · backup: pg_dump → /opt/fcd/backups (cron)
n8n: WF-2 валидация → R1 → injection guard → снимка от диска (vision) → Sentiment → Text Classifier
     → R6 → R2–R5 (Switch/Set) → AI Agent + PGVector tool (RAG) → R7/R8 → запис → Respond → WF-3
     Gemini (LLM, vision, embeddings) · Gmail (отговори, Send and Wait одобрение, отчет, аларми)
```

Правилата никога не ги решава LLM-ът: дните и сумата идват от `deliveries`, а R1–R8 са Switch/Set нодове с `rule_applied` и `status_reason` на всеки запис (`policy_version` = `v1.0-2026-12-13`). Подробно: ADR 0001–0006.

## n8n workflow-и (`n8n/`)

| Workflow | Тригер | Какво прави |
|---|---|---|
| WF-1 Knowledge Base Ingest | Manual | Изтрива старите chunk-ове на наръчника и зарежда 7-те секции (Gemini embeddings → Supabase Vector Store). Повторно пускане = без дубликати. |
| WF-2 Ticket Intake & Triage | Webhook `POST /fcd-intake` (Header Auth) | Валидация → R1 (доставка + имейл) → regex + LLM injection guard → анализ на снимката → Sentiment Analysis → Text Classifier → R6 → R2–R5 → AI Agent с RAG tool → R7/R8 → запис в `tickets` → отговор с номер → `security_log` → WF-3. AI грешка → `error_log` + Manual review; DB грешка → `error_log` + 500. |
| WF-3 Approval & Reply | Execute Workflow Trigger | Auto-answered / R5 → имейл на клиента. Waiting for approval → Gmail Send and Wait (Одобри/Откажи, редакция, коментар) → обновяване на статуса → имейл. |
| WF-4 Track Ticket | Webhook `POST /fcd-track` | Номер + имейл → статус и изпратения отговор (404 и при грешен имейл – без enumeration). |
| WF-5 Staff Send Reply | Webhook `POST /fcd-send` | Проверява служителя и статуса, изпраща редактирания отговор по Gmail, `Approved & sent`. |
| WF-6 Manager Assistant | Webhook `POST /fcd-assistant` | Само за manager: injection guard → AI Agent с read-only SQL tool (`fcd_readonly`), наръчника и Postgres памет (`fcd_memory`). |
| WF-7 Daily Report | Schedule 08:00 (Europe/Sofia) | Статистика за предходния ден по отдел, спешност, статус + AI обобщение → Gmail до мениджъра. |
| WF-9 Error Handler | Error Trigger | Неочаквани грешки от всички WF → `error_log` + имейл аларма. |

Retry On Fail е включен на AI, Supabase и Gmail нодовете; очакваните грешки минават през error outputs.

JSON файловете в `n8n/` са импортирани и тествани на живо (n8n 2.41.6) и се генерират от `scripts/build_n8n.py`. Две текстови подобрения след тестовете (резюме при fail-closed в WF-2 и напомняне към одобряващия в WF-3) са само в JSON-а. Те не съдържат credentials и лични имейли: след импорт се избират credentials по име и се попълват полетата в нода **Config** (виж [`docs/n8n-setup.md`](docs/n8n-setup.md)).

## Променливи и credentials (само имена)

**Сървър `deploy/.env` (chmod 600):** `APP_HOST`, `N8N_HOST`, `GHCR_OWNER`, `APP_VERSION`, `BACKUP_DIR`, `POSTGRES_PASSWORD`, `N8N_DB_PASSWORD`, `FCD_N8N_PASSWORD`, `FCD_APP_PASSWORD`, `FCD_READONLY_PASSWORD`, `FCD_MEMORY_PASSWORD`, `N8N_ENCRYPTION_KEY`, `N8N_WEBHOOK_SECRET` (шаблон: [`deploy/env.example`](deploy/env.example))
**App контейнер (от compose, само на сървъра):** `DATABASE_URL`, `N8N_BASE_URL`, `N8N_WEBHOOK_SECRET`, `UPLOAD_DIR`, `APP_ORIGIN`
**n8n Credentials:** FCD Postgres data (`fcd_n8n`), FCD Postgres read-only (`fcd_readonly`), FCD Postgres memory (`fcd_memory`), FCD Gemini, FCD Gmail (OAuth2), FCD Webhook secret (Header Auth)

Стъпки: [`docs/n8n-setup.md`](docs/n8n-setup.md) или автоматично с `deploy/n8n-bootstrap.sh`.

## Локално пускане

Целият стек локално (Docker): копирай `deploy/env.example` в `deploy/.env` (или `./deploy/make-env.sh 127.0.0.1`), после `cd deploy && docker compose up -d`. Само фронтендът: `npm ci && npm run dev` с `DATABASE_URL`, `N8N_BASE_URL`, `N8N_WEBHOOK_SECRET`, `UPLOAD_DIR`, `APP_ORIGIN` в средата.
Проверки: `npm run lint`, `npx next typegen && npx tsc --noEmit`, `npm test`, `npm run build`, `python3 scripts/check_n8n.py n8n/`, `bash scripts/scan_secrets.sh .`.

Тестовите сценарии (Приложение В + граници) са в [`test-data/cases.json`](test-data/cases.json):
```bash
python3 scripts/run_cases.py test-data/cases.json --url "$N8N_BASE_URL/webhook/fcd-intake" --secret-env N8N_WEBHOOK_SECRET --json
```

## Корекции на плана на Claude Code и защо

1. **Бизнес забележка – дневен отчет.** Докато Claude Code изготвяше плана, той беше прекъснат и към обхвата беше добавен „Дневен обобщен отчет“ за мениджъра. Планът получи WF-7 (Schedule 08:00, статистика от базата + кратко AI обобщение по Gmail), защото мениджърът иска една сутрешна картина, без да отваря таблото.
2. **Сигурност – helper функциите за RLS.** Първата версия на схемата имаше `is_staff()` / `is_manager()` като `SECURITY DEFINER` в `public`. Security Advisor ги маркира като извикваеми през `/rest/v1/rpc`. Планът беше коригиран: функциите са преместени в схема `app_private` (не е изложена в API), всички политики са пренасочени. Advisor-ът след това е чист.
3. **Миграция за ролята на паметта.** Планът предвиждаше `owner to fcd_memory` за таблицата с историята на чата; това не е позволено от ролята на MCP и дава повече права от нужното. Заменено е с точни `GRANT select, insert, delete`.

## Ограничения и следващи стъпки

- Rate limit-ът в `/api/*` е в паметта на една Vercel инстанция (достатъчно за PoC); следваща стъпка – Upstash/Vercel KV или Vercel Firewall правило.
- `kb_documents` е без ANN индекс (3072 измерения > лимита на HNSW за `vector`); за 7 секции пълното сканиране е мигновено. При голям наръчник – `halfvec` индекс или по-малък embedding.
- Работно време/празници не се изчисляват; „очакван отговор“ е текст по спешност.
- Кредитът/връщането не се извършва реално – PoC записва `compensation_eur` и изпраща отговора.
- Няма Cohere reranking и бонус „Пълен продукт“ (собствен сървър, CI/CD, GHCR).
- Тестовите имейли са `@example.com`; за получаване на реални имейли се добавя собствен адрес на 1–2 доставки само в базата (не в репото).

## Code review на бонуса (2026-12-13)

Преглед на всички промени спрямо задача 1 (`8485165..HEAD`: собствен вход, pg слой, `/api/photos`, `/api/internal/photo`, `/api/staff/*`, rate limit, `deploy/`, compose, Dockerfile, workflows, n8n builders).
- **Критични: 0.**
- **Поправени предупреждения:** (1) `create-staff.sh` при смяна на парола/роля вече изтрива старите сесии на акаунта; (2) backup файловете (лични данни) се създават с права `600` (`umask 077`).
- **Поправени при тестовете на живо:** брой дни от `DATE` в Europe/Sofia (беше +1); CREATE право на `fcd_memory` в собствената му схема; снимките към n8n по вътрешен route вместо файлов достъп.
- **Предложения (не са блокиращи):** rate limit-ът е в паметта на един контейнер (нулира се при рестарт); качени снимки без запитване не се трият автоматично (следваща стъпка: нощно почистване на файлове > 7 дни без ред в `tickets`).
- **Добро:** параметризиран SQL навсякъде, zod на всеки вход, timing-safe сравнения (пароли, секрет), dummy хеш срещу user enumeration, httpOnly/Secure/SameSite=strict сесии + Origin, magic bytes, non-root образ, actions на SHA.

## Security review на бонуса (CSO, 2026-12-13)

Пълен `/cso` одит (daily режим, 8/10 праг) на новото репо и инфраструктурата, повторен след последните промени (`/api/internal/photo`, права на `fcd_memory`):
- **Critical: 0 · High: 0 · Medium: 1 (поправен).**
- **Поправено:** rate limit-ът ползваше първия адрес от `X-Forwarded-For`, който зад NGINX Proxy Manager се контролира от клиента → заобикаляне на лимита за `/api/tickets` (разходи за Gemini) и `/api/auth/login`. Сега се ползва `X-Real-IP` от proxy-то (или последният XFF запис); тест `tests/client-ip.test.mjs`.
- **Проверено без находки:** няма тайни в git историята (AIza/GOCSPX/ghp_/ключове), `.env*` е в `.gitignore`, `npm audit --omit=dev` = 0; всички GitHub Actions са закачени към SHA, `permissions` са минимални, няма `pull_request_target`; образът работи като non-root; публикувани портове само 80/443 (NPM) и 9443 (Portainer, само админ IP), NPM админ на 127.0.0.1; Postgres и n8n не са публични; всички 4 webhook-а искат Header Auth, одобренията в Gmail са подписани (`signature=`); SQL само с параметри (имената на таблици в `/api/staff/logs` са от фиксиран списък); собствените сесии: 32 байта случаен токен, в базата само sha256, httpOnly + Secure + SameSite=strict, Origin проверка; снимки: magic bytes, 5 MB, regex за пътя (path traversal → 400); AI текстът се показва като plain text; CSP `frame-ancestors 'none'`.
- **Повторна проверка на новите промени:** `/api/internal/photo` иска X-Webhook-Secret (timing-safe), отказва всяка заявка с `X-Real-IP` (NPM го слага винаги, клиентът не може да го махне), валидира пътя с regex → не е достъпен от интернет; n8n вече няма достъп до диска със снимките; `fcd_memory` има CREATE само в `agent_memory`. Нови находки: 0.
- **Приети рискове:** Portainer има docker.sock (root на хоста) → само от админ IP + силна парола; n8n UI е публично (вход с owner акаунт); backup-ът е на същия диск (следваща стъпка: копие извън сървъра).

## Code review и security review

**/code-review (high, целият проект)** – 10 находки, всички поправени (commit `fix: code-review findings`):

| # | Находка | Поправка |
|---|---|---|
| 1 | Мрежова грешка оставяше формите в безкрайно „Изпращане…“ | `postJson` хваща грешката и връща човешко съобщение |
| 2 | Timeout на прокси (55 s) при вече записано запитване → дублиране при повторен опит | Съобщението казва „може вече да е прието, проверете имейла“; по-малко retries на AI нодовете |
| 3 | Твърде широки regex-и за injection („act as soon as…“, „update on…“) | По-конкретни шаблони в WF-2 и WF-6, тествани |
| 4 | Неотговорено одобрение (3 дни) оставаше „Waiting for approval“ завинаги | WF-3 → Manual review + `error_log` (APPROVAL_TIMEOUT) |
| 5 | WF-5 позволяваше втори имейл след вече изпратен отговор (R5) | 409 CONFLICT при `reply_sent_at` |
| 6 | Табовете „Сигурност“/„Грешки“ показваха редове от другата таблица | Резултатът е обвързан с таба, грешка → съобщение |
| 7 | Грешното име на нод в `error_log` за снимки | Отделен error нод за всяка стъпка |
| 8 | Снимката се качваше наново при всеки опит | Пътят се преизползва за същия файл |
| 9–10 | Разминаване с API договора и CLAUDE.md | Договорът и правилата са обновени |

**/security-review (CSO)** – няма HIGH/MEDIUM уязвимости с увереност ≥ 8/10. Проверено: zod + whitelist на отговорите, Header Auth на всички webhook-и, повторна проверка на служител/мениджър в n8n, без PostgREST filter injection, фиксиран хост при сваляне на снимката (без SSRF/path traversal), имейли само към адреса от `deliveries` или от Config, RLS/grants за anon и не-служители, column grant + guard trigger за служители, `fcd_readonly` само SELECT на избрани колони, отделна памет за всеки мениджър, без `dangerouslySetInnerHTML`, без ключове в репото.
Бележки под прага (за production): линковете за одобрение от Gmail „Send and Wait“ са подписани (`signature=`, проверено на n8n 2.41.6); проследяването е по номер + имейл (по условие) с rate limit; R1 потвърждава дали номер и имейл си съвпадат (ниско въздействие).

**Втори кръг след тестовете на живо (code-review плъгин + CSO одит, daily mode, праг 8/10):**
- Code review: 1 предупреждение (правилото „без SQL – без числа“ в асистента беше твърде общо и можеше да блокира въпроси за политиката) → уточнено; `run_cases.py` замества само `${NAME}`. Предложението да се махне „пропускане/пауза“ от отговора при R5 е **отхвърлено** – условието го изисква.
- CSO: **0 находки**. Проверено: история на git (без ключове), `npm audit --omit=dev` (0 уязвимости, без install скриптове), 4 webhook-а с Header Auth, подписани линкове за одобрение, имейли само като текст (`< >` премахнати), без `dangerouslySetInnerHTML`/`eval`, `fcd_readonly` проверен на живо (няма достъп до имейли, съобщения, `auth.users`, `staff`, логове; само SELECT), `fcd_memory` няма достъп до `tickets`, асистентът е само за `manager` и в Vercel, и в n8n. Supabase Security Advisor: само „Leaked Password Protection“ (функция на платения план).
- Под прага (за production): косвен prompt injection от `ai_summary` към асистента на мениджъра (въздействие: само подвеждащ текст, ролята е само за четене); качване на файлове в `incoming/` без лимит на брой (частен bucket, n8n проверява magic bytes).
