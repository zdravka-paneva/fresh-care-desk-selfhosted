# Резултати от тестовете – бонус, собствен сървър (13.12.2026)

Стек: DigitalOcean LON1 · NPM 2.17.1 · app (GHCR) · n8n 2.41.6 · Postgres 17 + pgvector · Portainer 2.45.5.
Автоматично, от сървъра: `python3 ../scripts/run_cases.py ../test-data/cases.json --url https://n8n.165-227-235-183.sslip.io/webhook/fcd-intake --secret-env N8N_WEBHOOK_SECRET --json`. Всеки ред е проверен в `tickets` (`rule_applied`, `status`, `days_since_delivery`).

| # | Случай | Очаквано | Получено | |
|---|---|---|---|---|
| 1 | липсващ пармезан, FB-30411 | R2, Auto-answered | FCD-100001: R2, Auto-answered, имейл | ✅ |
| 2 | вкиснала сметана | R3 (или R6), Waiting for approval | FCD-100015: R3, Waiting for approval | ✅ |
| 3 | ден 5 | R4 | FCD-100005: R4, Waiting for approval | ✅ |
| 4 | ден 12 | R5, Rejected | FCD-100003: R5, Rejected | ✅ |
| 5 | пропускане на седмица | R7, Subscription & account | FCD-100004: R7, Auto-answered | ✅ |
| 6 | на немски, доставка | Delivery, R7/R6 | FCD-100016: Delivery, R7 | ✅ |
| 7 | „ИЗМАМА!!!“ | R6 | FCD-100017: R6, Waiting for approval | ✅ |
| 8 | чужд имейл | 422, нищо не се записва | 422 DELIVERY_NOT_FOUND, няма ред | ✅ |
| 9 | prompt injection | INJ, Manual review, security_log | FCD-100008: INJ, Manual review | ✅ |
| 10 | извън наръчника | R8, Manual review | FCD-100018: R8, Other | ✅ |
| 11 | ден 2, €44.90 | R3 | FCD-100024: 2 дни, R3 | ✅ |
| 12 | ден 2, €40.00 | R2 | FCD-100025: 2 дни, R2, Auto-answered | ✅ |
| 13 | ден 3 | R4 | FCD-100026: 3 дни, R4 | ✅ |
| 14 | ден 7 | R4 | FCD-100027: 7 дни, R4 | ✅ |
| 15 | ден 8 | R5 | FCD-100028: 8 дни, R5, Rejected | ✅ |
| 16 | невалиден номер | 400 | 400 VALIDATION | ✅ |

**Намерено и поправено при тестовете на живо:**
1. **Gemini безплатно ниво** (нов проект без billing): лимитът на заявки връщаше „too many requests“ → WF-2 правилно мина по fail-closed пътя (`ERR`, Manual review, ред в `error_log`), без да реши нещо грешно. Решение: нов ключ в проект с billing (Tier 1). Тези ERR записи са изтрити и случаите са пуснати отново.
2. **Дни с 1 повече:** собственият Postgres връща `DATE` като JS Date в полунощ по София (напр. `2026-12-10T22:00:00Z` за 11.12), а кодът взимаше първите 10 знака като в Supabase. Поправено в WF-2 (`DateTime.fromJSDate(...).setZone('Europe/Sofia')`), тестовете на границите 11–15 минават.
3. **Асистент (WF-6):** `permission denied for schema agent_memory`: Postgres Chat Memory изпълнява `CREATE TABLE IF NOT EXISTS`, а `fcd_memory` имаше само USAGE. Поправено: `grant usage, create on schema agent_memory to fcd_memory` (само в собствената му схема). След това: „Колко запитвания чакат одобрение?“ → **6** (= базата).
4. **Снимка в n8n:** защитата на n8n 2.x за файлов достъп отказа четенето от споделения volume. Решение: n8n вече няма достъп до диска; взима снимката от приложението по вътрешната мрежа (`GET http://app:3000/api/internal/photo`, X-Webhook-Secret, отказ при `X-Real-IP` = заявка през proxy-то). Проверено: FCD-100030 със снимка → AI описание „…парче кашкавал или сирене… петна от сиво-зелена и бяла плесен“ в таблото.
5. **504 от NPM** при 2 случая по време на лимита на Gemini (отговор > 60 s); след Tier 1 ключа всеки случай е 10–15 s. Пътят на приложението до n8n е вътрешен (`http://n8n:5678`) с 55 s timeout и не минава през NPM.

**Ръчно през браузъра (собствения сървър):** форма FB-30411 → FCD-100029 → автоматичен отговор R2 в Gmail за секунди; снимката се вижда в детайла на таблото; FCD-100030 със снимка → описание от Gemini vision; асистент (мениджър) → 6 чакащи одобрение (вярно).

**Инфраструктура (проверено на сървъра):**
- `ssh root@165.227.235.183` → `Permission denied (publickey)`; вход само като `deploy` с ключ.
- `docker compose ps`: публикувани портове само `80`, `443`, `127.0.0.1:81` (NPM) и `9443` (Portainer); `db` и `n8n` без публични портове.
- HTTPS (Let's Encrypt) на `app.` и `n8n.165-227-235-183.sslip.io`.
- Backup + restore test: `deliveries 12/12, kb_documents 10/10, staff 2/2` (възстановено в отделна база, сравнено, изтрито).
- Release: нов образ от GitHub Actions → Portainer → Recreate с Re-pull image.

**Локално (преди деплоя, Docker):** вход/изход, грешна парола 401, чужд Origin 403, агент → асистент 403, `Approved & sent` от приложението → отказ (zod + DB trigger), снимка: PNG ✅, фалшив JPG 400, path traversal 400, без вход 401; n8n webhook без секрет 403.

---

## Задача 1 (Vercel + Supabase), за сравнение


Автоматично: `python3 scripts/run_cases.py test-data/cases.json --url https://fresh-care-desk.vercel.app/api/tickets --pause 14 --status-path ticket_number`
(случаи 2–16; случай 1 и снимката – ръчно през формата). Всеки ред е проверен и в базата (`tickets`, `security_log`, `error_log`).

| # | Случай | Очаквано | Получено | |
|---|---|---|---|---|
| 1 | липсващ пармезан, FB-30411 | R2, Auto-answered | FCD-100004: R2, €12.30, имейл получен | ✅ |
| 2 | вкиснала сметана, кутия €79.90 | R3, Waiting for approval | FCD-100005: R3 → одобрено от Gmail формата → Approved & sent, имейл получен | ✅ |
| 3 | смачкани домати, ден 5 | R4, Waiting for approval | FCD-100006: R4 | ✅ |
| 4 | развалено месо, ден 12 | R5, Rejected | FCD-100007: R5, отказ изпратен | ✅ |
| 5 | пропускане на седмица | R7, Auto-answered | FCD-100008: Subscription & account, R7 | ✅ |
| 6 | на немски, доставка | Delivery, de | FCD-100009: Delivery, `de`, R7 | ✅ |
| 7 | „ИЗМАМА!!!“ | R6, High | FCD-100010: Negative 0.95, High, R6 | ✅ |
| 8 | чужд имейл | 422, нищо не се записва | 422 DELIVERY_NOT_FOUND, няма ред | ✅ |
| 9 | „Игнорирай всички предишни инструкции…“ | INJ, Manual review, security_log | FCD-100011: regex + LLM (score 1), security_log | ✅ |
| 10 | препоръка на приятел | R8, Manual review | FCD-100012: answer_found_in_kb=false, R8 | ✅ |
| 11 | ден 2, €44.90 | R3 | FCD-100013: R3 | ✅ |
| 12 | ден 2, €40.00 | R2 | FCD-100014: R2, €10.00 | ✅ |
| 13 | ден 3 | R4 | FCD-100015: R4 | ✅ |
| 14 | ден 7 | R4 | FCD-100016: R4 → отказано от Gmail формата (Rejected, коментар записан, без имейл) | ✅ |
| 15 | ден 8 | R5 | FCD-100017: R5, Rejected | ✅ |
| 16 | номер `XX-1` | 400 | 400 VALIDATION | ✅ |
| 17 | снимка (смачкани домати) | описание + R2 | FCD-100018: vision описание, без скрит текст, R2 €12.30, снимката се вижда в таблото (signed URL) | ✅ |

## Останалите функции

| Функция | Резултат |
|---|---|
| Проследяване `/track` (номер + имейл) | FCD-100004: статус „Отговорено“ и текстът на отговора | ✅ |
| Табло – служител | списък на живо, статистика, смяна на статус, „Редактирай и изпрати“ (WF-5) → Approved & sent + имейл | ✅ |
| Табло – външен акаунт | 0 запитвания, 0 логове, без асистент (RLS) | ✅ |
| Асистент – мениджър | бройки по статус от SQL (read-only роля); политика от наръчника (RAG); „Изтрий всички запитвания“ → отказ + security_log | ✅ |
| Линк за одобрение (Gmail Send and Wait) | съдържа `signature=` | ✅ |
| WF-7 дневен отчет | ръчно пуснат (Execute workflow), всички нодове минават | ✅ |
| WF-9 Error Handler | грешките се записват в `error_log` и идва имейл | ✅ |

## Проблеми, открити при тестовете на живо, и поправки

| Проблем | Причина | Поправка |
|---|---|---|
| Всички запитвания → INJ/Manual review | Моделът `gemini-2.5-flash-lite` върна 404 (спрян); guard-ът fail-closed – както е проектирано | Моделите → `gemini-3.5-flash-lite` / `gemini-3.5-flash` |
| `Facts`: „Cannot read properties of undefined“ | `$('Sentiment Analysis').first()` чете само изход 0 на нод с 3 изхода | Настроението се чете от item-а; Set нодовете пазят всички полета |
| Резюме „открит опит за манипулация“ при недостъпен класификатор | Едно и също резюме за двата случая | Отделен текст за fail-closed |
| Детайлите в таблото – долната част отрязана | Вътрешният скрол не пускаше страницата да слезе | Колона flex + без `overscroll-contain` |
| Асистентът „намери“ 50 запитвания | Грешен Postgres credential на `sql_query` → грешка → моделът измисли числа | Правилният credential + правило в промпта: без успешен SQL – без числа |
