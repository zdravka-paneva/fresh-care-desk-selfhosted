-- Fresh Care Desk – self-hosted schema (same tables as the Supabase PoC, without Supabase Auth/Storage/RLS helpers).
-- Access control = least-privilege Postgres roles:
--   fcd_n8n       n8n workflows (owner of the data, writes tickets/logs/kb)
--   fcd_app       Next.js app (staff auth, reads tickets/logs, may change only status/handled_by)
--   fcd_readonly  SQL tool of the manager's AI agent (SELECT on non-personal columns, read-only, 5 s)
--   fcd_memory    Postgres Chat Memory of the agent (own schema)
create extension if not exists vector;
create extension if not exists pgcrypto;
create extension if not exists "uuid-ossp";

revoke create on schema public from public;
grant usage, create on schema public to fcd_n8n;
grant usage on schema public to fcd_app, fcd_readonly;

set role fcd_n8n;

create table deliveries (
  delivery_number text primary key check (delivery_number ~ '^FB-[0-9]{5}$'),
  customer_name   text not null check (char_length(customer_name) between 2 and 100),
  customer_email  text not null check (customer_email = lower(btrim(customer_email))),
  box_type        text not null check (box_type in ('Classic','Family','Veggie','Fit')),
  recipes_count   smallint not null check (recipes_count between 1 and 10),
  portions        smallint not null check (portions between 1 and 10),
  box_label       text generated always as (box_type || ' – ' || recipes_count::text || ' рецепти × ' || portions::text || ' порции') stored,
  delivery_date   date not null,
  amount_eur      numeric(10,2) not null check (amount_eur >= 0),
  delivery_status text not null check (delivery_status in ('Доставена','В доставка','Планирана','Неуспешна')),
  created_at      timestamptz not null default now()
);
create index deliveries_email_idx on deliveries (customer_email);

create table staff (
  id            uuid primary key default gen_random_uuid(),
  email         text not null unique check (email = lower(email)),
  full_name     text not null,
  role          text not null default 'agent' check (role in ('agent','manager')),
  active        boolean not null default true,
  password_hash text not null,
  created_at    timestamptz not null default now()
);

create table staff_sessions (
  token_hash text primary key,
  staff_id   uuid not null references staff(id) on delete cascade,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null
);
create index staff_sessions_expires_idx on staff_sessions (expires_at);

create sequence ticket_number_seq start with 100001;
create table tickets (
  id                     uuid primary key default gen_random_uuid(),
  ticket_number          text not null unique default ('FCD-' || lpad(nextval('ticket_number_seq')::text, 6, '0')),
  created_at             timestamptz not null default now(),
  updated_at             timestamptz not null default now(),
  delivery_number        text not null references deliveries(delivery_number) on delete restrict,
  customer_name          text not null check (char_length(customer_name) between 2 and 100),
  customer_email         text not null check (customer_email = lower(customer_email)),
  message                text not null check (char_length(message) between 1 and 2000),
  photo_path             text check (photo_path is null or photo_path ~ '^incoming/[0-9a-f-]{36}\.(jpg|png|webp)$'),
  photo_description      text,
  language               text check (language is null or language ~ '^[a-z]{2}$'),
  department             text check (department in ('Quality & missing items','Delivery','Subscription & account','Billing & payments','Other')),
  sentiment              text check (sentiment in ('Positive','Neutral','Negative')),
  sentiment_strength     numeric(4,3) check (sentiment_strength between 0 and 1),
  sentiment_confidence   numeric(4,3) check (sentiment_confidence between 0 and 1),
  urgency                text not null default 'Low' check (urgency in ('Low','Medium','High')),
  ai_summary             text,
  ai_draft_reply         text,
  final_reply            text,
  compensation_requested boolean not null default false,
  affected_recipes       smallint check (affected_recipes between 1 and 10),
  compensation_eur       numeric(10,2) check (compensation_eur >= 0),
  answer_found_in_kb     boolean,
  injection_detected     boolean not null default false,
  days_since_delivery    integer,
  box_amount_eur         numeric(10,2),
  rule_applied           text check (rule_applied in ('R2','R3','R4','R5','R6','R7','R8','INJ','ERR')),
  status                 text not null default 'New' check (status in ('New','Auto-answered','Waiting for approval','Approved & sent','Rejected','Manual review','Closed')),
  status_reason          text not null default 'Ново запитване.',
  handled_by             text,
  approval_comment       text,
  reply_sent_at          timestamptz,
  ai_raw                 jsonb,
  policy_version         text
);
create index tickets_status_created_idx on tickets (status, created_at desc);
create index tickets_created_idx on tickets (created_at desc);
create index tickets_delivery_idx on tickets (delivery_number);

create or replace function set_updated_at() returns trigger language plpgsql as $$
begin new.updated_at := now(); return new; end; $$;
create trigger tickets_set_updated_at before update on tickets for each row execute function set_updated_at();

-- The web app may never set the "an e-mail was sent" statuses (only n8n does, after sending).
create or replace function guard_app_ticket_update() returns trigger language plpgsql as $$
begin
  if current_user = 'fcd_app' and new.status is distinct from old.status
     and new.status in ('Auto-answered','Approved & sent') then
    raise exception 'Status % can only be set by the system', new.status using errcode = '42501';
  end if;
  return new;
end; $$;
create trigger tickets_guard_app_update before update on tickets for each row execute function guard_app_ticket_update();

create table security_log (
  id               bigint generated always as identity primary key,
  created_at       timestamptz not null default now(),
  ticket_id        uuid references tickets(id) on delete set null,
  delivery_number  text,
  customer_email   text,
  source_field     text not null check (source_field in ('message','photo','assistant_message')),
  original_text    text not null,
  detection_reason text not null,
  detector         text not null check (detector in ('regex','llm','vision','agent','fail_closed')),
  score            numeric(4,3) check (score between 0 and 1)
);
create index security_log_created_idx on security_log (created_at desc);
create index security_log_ticket_idx on security_log (ticket_id);

create table error_log (
  id             bigint generated always as identity primary key,
  created_at     timestamptz not null default now(),
  workflow_name  text,
  node_name      text,
  error_code     text,
  error_message  text,
  execution_id   text,
  execution_url  text,
  payload        jsonb
);
create index error_log_created_idx on error_log (created_at desc);

-- Handbook chunks for RAG (column names = n8n PGVector Vector Store defaults). 3072 dims = gemini-embedding-001.
create table kb_documents (
  id        uuid primary key default gen_random_uuid(),
  text      text,
  metadata  jsonb,
  embedding vector
);
create index kb_documents_source_idx on kb_documents ((metadata->>'source'));

reset role;

-- fcd_app: staff login + dashboard
grant select on deliveries, tickets, security_log, error_log to fcd_app;
grant update (status, handled_by) on tickets to fcd_app;
grant select on staff to fcd_app;
grant select, insert, delete on staff_sessions to fcd_app;

-- fcd_readonly: analytics only, no names / e-mails / messages / replies
alter role fcd_readonly set default_transaction_read_only = on;
alter role fcd_readonly set statement_timeout = '5s';
alter role fcd_readonly set search_path = public;
grant select (id, ticket_number, created_at, updated_at, delivery_number, language, department, sentiment,
              sentiment_strength, urgency, compensation_requested, affected_recipes, compensation_eur,
              answer_found_in_kb, injection_detected, days_since_delivery, box_amount_eur, rule_applied,
              status, status_reason, handled_by, reply_sent_at, ai_summary)
  on tickets to fcd_readonly;
grant select (delivery_number, box_type, recipes_count, portions, box_label, delivery_date, amount_eur, delivery_status)
  on deliveries to fcd_readonly;

-- fcd_memory: chat history of the manager's agent
create schema agent_memory;
grant usage, create on schema agent_memory to fcd_memory;  -- Postgres Chat Memory runs CREATE TABLE IF NOT EXISTS
create table agent_memory.n8n_chat_histories (
  id         serial primary key,
  session_id varchar(255) not null,
  message    jsonb not null
);
create index n8n_chat_histories_session_idx on agent_memory.n8n_chat_histories (session_id);
grant select, insert, delete on agent_memory.n8n_chat_histories to fcd_memory;
grant usage, select on sequence agent_memory.n8n_chat_histories_id_seq to fcd_memory;
alter role fcd_memory set search_path = agent_memory;
alter role fcd_memory set statement_timeout = '5s';

-- Seed: Appendix B deliveries (+ boundary test deliveries); dates relative to the day the database is created.
insert into deliveries (delivery_number, customer_name, customer_email, box_type, recipes_count, portions, delivery_date, amount_eur, delivery_status) values
  ('FB-30411', 'Виктория Ангелова', 'viktoria.angelova@example.com', 'Classic', 3, 2, current_date - 1,  36.90, 'Доставена'),
  ('FB-30412', 'Стефан Маринов',    's.marinov@example.com',         'Family',  4, 4, current_date - 1,  79.90, 'Доставена'),
  ('FB-30413', 'Радост Илиева',     'radost.ilieva@example.com',     'Classic', 3, 2, current_date - 5,  36.90, 'Доставена'),
  ('FB-30414', 'Камен Петков',      'kamen.petkov@example.com',      'Veggie',  3, 2, current_date - 12, 34.90, 'Доставена'),
  ('FB-30415', 'Jonas Weber',       'jonas.weber@example.de',        'Classic', 3, 2, current_date,      36.90, 'В доставка'),
  ('FB-30416', 'Илияна Тодорова',   'iliyana.t@example.com',         'Fit',     4, 2, current_date - 2,  44.90, 'Доставена'),
  ('FB-30417', 'Борис Христов',     'b.hristov@example.com',         'Veggie',  3, 2, current_date - 1,  34.90, 'Доставена'),
  ('FB-30418', 'Надя Колева',       'nadya.koleva@example.com',      'Classic', 3, 2, current_date - 6,  36.90, 'Доставена'),
  ('FB-30419', 'Тест Граница',      'test.boundary40@example.com',   'Fit',     4, 2, current_date - 2,  40.00, 'Доставена'),
  ('FB-30420', 'Тест Дентри',       'test.day3@example.com',         'Classic', 3, 2, current_date - 3,  36.90, 'Доставена'),
  ('FB-30421', 'Тест Денседем',     'test.day7@example.com',         'Classic', 3, 2, current_date - 7,  36.90, 'Доставена'),
  ('FB-30422', 'Тест Деносем',      'test.day8@example.com',         'Classic', 3, 2, current_date - 8,  36.90, 'Доставена');
