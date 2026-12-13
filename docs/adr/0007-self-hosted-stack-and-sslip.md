# ADR 0007 – Собствен сървър (бонус „Пълен продукт“) и адреси през sslip.io

## Контекст
Бонусът изисква целият продукт да работи на собствен VPS (без Vercel и Supabase): app, Postgres+pgvector, n8n, NGINX Proxy Manager, Portainer в един docker compose; собствен вход за служители; качване на снимки на сървъра; DNS `app.<домейн>` и `n8n.<домейн>` с Let's Encrypt. Нямаме собствен домейн, а решението на задача 1 трябва да остане непокътнато.

## Решение
- **Отделно копие:** ново репо `fresh-care-desk-selfhosted`, нов дроплет, нов n8n, нова база, нов Gemini ключ, нов OAuth клиент за Gmail. Нищо от задача 1 не се пипа.
- **Адреси:** `app.165-227-235-183.sslip.io` и `n8n.165-227-235-183.sslip.io`. sslip.io е публичен DNS, който връща IP-то, записано в името. Това са истински публични имена, затова Let's Encrypt издава валидни сертификати (HTTP-01 през порт 80 в NPM). Смяна към собствен домейн: два A-записа + нов сертификат в NPM + `APP_HOST`/`N8N_HOST` в `.env`.
- **Вход за служители:** собствена реализация вместо Auth.js/Better Auth: scrypt хешове, таблица `staff_sessions` (пазим само sha256 на токена), httpOnly + Secure + SameSite=strict бисквитка, Origin проверка на всяка промяна, rate limit на входа. Минимален код, без външна зависимост, лесен за одит.
- **Данни:** Postgres 17 + pgvector с отделни роли по най-малки права: `fcd_app` (само нужните SELECT/UPDATE, trigger забранява `Auto-answered`/`Approved & sent`), `fcd_n8n` (собственик на данните), `fcd_readonly` (SQL tool на асистента, само колони без лични данни, read-only, 5 s), `fcd_memory` (памет на чата), `n8n` (собствена база на n8n).
- **Снимки:** volume `uploads`, запис само през `/api/photos` (Origin, rate limit, 5 MB, magic bytes, име `incoming/<uuid>.<ext>`), четене от персонала през `/api/staff/photo`, n8n я взима от приложението по вътрешната мрежа (`GET http://app:3000/api/internal/photo` със секрета; отказва се, ако заявката идва през proxy-то).
- **Realtime:** таблото опреснява на 5 s (спира, когато табът е скрит) вместо Supabase Realtime.
- **Мрежа:** публикува портове само NPM (80/443; админ панелът 81 е вързан на 127.0.0.1 и се ползва през SSH тунел). Postgres и n8n са само във вътрешни docker мрежи (`backend`); app → n8n по `http://n8n:5678` с `X-Webhook-Secret`. Portainer е на 9443, отворен в DO Firewall само за IP-то на администратора.
- **Доставка:** GitHub Actions (actions закачени към SHA): PR → lint, typecheck, тестове, проверка на n8n, build; merge в main → образ `ghcr.io/zdravka-paneva/fresh-care-desk-selfhosted:1.0.<run>` + `latest`. Без автоматичен deploy: нова версия се пуска ръчно в Portainer (Stack/Container → Recreate с pull) или с `docker compose pull app && docker compose up -d app`.

## Последици
- sslip.io е външна зависимост за DNS; за продукция се сменя с собствен домейн (стъпките са горе).
- Сървърът е единична точка на отказ; backup-ът (pg_dump всяка нощ, 14 дни) е на същия диск. Следваща стъпка: копие извън сървъра (DO Spaces) и DO Backups.
- Собственият вход няма „забравена парола“ и 2FA; акаунтите се създават от администратор с `deploy/create-staff.sh`.
