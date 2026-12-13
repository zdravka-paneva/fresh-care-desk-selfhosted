# n8n: импорт и ръчни стъпки

Целева версия: self-hosted **n8n 2.41.x** (HTTPS). В n8n 2.x промените се пускат в production с **Publish** (не с превключвателя Active от 1.x).

Стойности на ключове никъде в репото и в чата. Паролите на ролите са в `/opt/fcd/app/deploy/.env` на сървъра (chmod 600); в n8n се въвеждат само в Credentials.

## 1. Credentials (n8n → Credentials → Add)

Postgres е в същата docker мрежа: **Host `db`, Port `5432`, Database `freshcare`, SSL `disable`**.

| Име (препоръчано) | Тип | Стойности | Ползва се в |
|---|---|---|---|
| `FCD Postgres data` | Postgres | User `fcd_n8n`, парола = `FCD_N8N_PASSWORD` от `.env` | WF-1…WF-9 (Postgres и PGVector нодове) |
| `FCD Postgres read-only` | Postgres | User `fcd_readonly`, парола = `FCD_READONLY_PASSWORD` | WF-6 (SQL tool) |
| `FCD Postgres memory` | Postgres | User `fcd_memory`, парола = `FCD_MEMORY_PASSWORD` | WF-6 (chat memory) |
| `FCD Gemini` | Google Gemini (PaLM) API | **нов** ключ от Google AI Studio | WF-1, WF-2, WF-6, WF-7 |
| `FCD Gmail` | Gmail OAuth2 | **нов** OAuth client (Web) в Google Cloud; redirect `https://n8n.<IP>.sslip.io/rest/oauth2-credential/callback` | WF-3, WF-5, WF-7, WF-9 |
| `FCD Webhook secret` | Header Auth | Name `X-Webhook-Secret`, Value = `N8N_WEBHOOK_SECRET` от `.env` | WF-2, WF-4, WF-5, WF-6 |

## 2. Импорт (в този ред)

1. `WF-9_Error_Handler.json`
2. `WF-3_Approval_Reply.json`
3. `WF-1_Knowledge_Base_Ingest.json`
4. `WF-2_Ticket_Intake_Triage.json`
5. `WF-4_Track_Ticket.json`, `WF-5_Staff_Send_Reply.json`, `WF-6_Manager_Assistant.json`, `WF-7_Daily_Report.json`

След импорт: отвори всеки нод с червен триъгълник и избери credential-а от таблицата.

## 3. Настройки след импорт

| Workflow | Нод | Какво |
|---|---|---|
| всички | Settings → Error Workflow | `WF-9 Error Handler` |
| WF-2, WF-3, WF-4, WF-5, WF-6 | `Config` → `n8n_url` | базовият URL на n8n (за линк към изпълнението в `error_log`) |
| WF-3 | `Config` | `approver_email` = твоят имейл; `app_url` = `https://app.<IP>.sslip.io` |
| WF-7 | `Config` → `manager_email` | имейл на мениджъра |
| WF-9 | `Config` → `admin_email` | имейл за аларми |
| WF-2 | `Run WF-3 Approval & Reply` | From list → `WF-3 Approval & Reply` |

## 4. Активиране и първо зареждане

1. Пусни **WF-1** ръчно (Execute workflow). Изтрива старите редове с `metadata.source = freshbox-handbook` и зарежда наново 7-те секции → без дубликати при повторно пускане. Провери: `select count(*) from kb_documents` = 7 (или повече chunk-а, ако секция е разделена).
2. **Publish** на WF-2, WF-3, WF-4, WF-5, WF-6, WF-7, WF-9. WF-3 е sub-workflow, но също трябва да е публикуван: production изпълнението на WF-2 вика публикуваната му версия.
3. Приложението вече знае адреса и секрета от `.env` (docker compose): `N8N_BASE_URL=http://n8n:5678` по вътрешната мрежа.

## 5. Бърза проверка с curl

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST "https://n8n.<IP>.sslip.io/webhook/fcd-intake" -H 'Content-Type: application/json' -d '{}'
```
Очаквано: `403` (без секрет). Със секрет и празно тяло: `400 VALIDATION`.

Случаи 1 и 2 (FB-30411, FB-30412) ползват имейла на собственика на проекта, сложен само в базата. Задай го преди пускане:
```bash
export OWN_EMAIL='<имейлът от deliveries за FB-30411>'
```
```bash
python3 scripts/run_cases.py test-data/cases.json --url "$N8N_BASE_URL/webhook/fcd-intake" --secret-env N8N_WEBHOOK_SECRET --json
```
Отговорът към клиента нарочно не съдържа статус и правило; полето `expect_db` във всеки случай казва какво да видиш в таблото (или с `select ticket_number, department, sentiment, urgency, rule_applied, status from tickets order by created_at desc limit 16`).

## 6. Демо дати

Seed-ът е направен на 2026-12-13 с `current_date - N`. Ако демото е в друг ден, изпълни в Portainer → контейнер `fcd-db-1` → Console (`psql -U postgres -d freshcare`): „Измести `delivery_date` на всички доставки така, че отместването спрямо днес да е като в Приложение Б (FB-30411 −1, FB-30412 −1, FB-30413 −5, FB-30414 −12, FB-30415 0, FB-30416 −2, FB-30417 −1, FB-30418 −6, FB-30419 −2, FB-30420 −3, FB-30421 −7, FB-30422 −8).“
