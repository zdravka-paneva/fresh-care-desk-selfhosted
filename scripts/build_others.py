"""WF-1, WF-3, WF-4, WF-5, WF-6, WF-7, WF-9."""
import json
from n8nlib import (WF, IF, CODE, SET, WEBHOOK, RESPOND_STATIC, RESPOND_DYNAMIC, RESPOND_JSON, SB_GET, SB_INSERT,
                    SB_UPDATE_BY_ID, GEMINI, PARSER, CHAIN, GMAIL_SEND, ERR_JS, read_prompt, uid)

HANDBOOK = [
    ("1. Работно време и контакти",
     "Обслужването на клиенти работи от понеделник до петък, 09:00–18:00. На запитвания, получени извън работно време, се отговаря в следващия работен ден. Целево време за първи отговор: 1 работен ден; за спешни случаи: 4 работни часа. Телефон: +359 2 000 0101 (измислен). Имейл: hello@freshbox.example."),
    ("2. Доставка",
     "Доставяме в София, Пловдив и Варна всеки ден, в двучасов времеви прозорец между 08:00 и 22:00, който клиентът избира в профила си. Доставката е включена в цената на кутията. Продуктите пристигат в термокутия с ледени пакети и остават свежи до 12 часа след доставката, ако кутията не е отваряна. Ако куриерът не завари никого, оставя кутията на мястото, посочено в профила, или се обажда на клиента. Ако кутията не е пристигнала до края на избрания прозорец, клиентът ни пише или се обажда в същия ден с номера на доставката; тогава проверяваме с куриера до 2 часа. Адресът и времевият прозорец се сменят в профила до сряда 23:59 за доставките от следващата седмица."),
    ("3. Абонамент и профил",
     "Клиентът може да пропусне седмица, да паузира абонамента до 4 седмици или да смени менюто и броя порции от профила си до сряда 23:59 за следващата седмица. След този срок кутията вече е поръчана от склада и не може да бъде променена или пропусната. Абонаментът може да се прекрати по всяко време от профила, без такса; вече таксуваните кутии се доставят. Новите рецепти за следващата седмица се публикуват всеки четвъртък."),
    ("4. Качество и рекламации",
     "Ако продукт липсва, е повреден или развален, клиентът ни пише до 2 дни след датата на доставка, по възможност със снимка. В този срок компенсираме с кредит в профила за стойността на засегнатите рецепти; кредитът се приспада автоматично от следващото плащане. Ако е засегната цялата кутия, екипът може да одобри връщане на сумата по картата до 5–7 работни дни. Сигнали, получени от 3 до 7 дни след доставката, се разглеждат индивидуално от отдела по качество до 3 работни дни. След 7 дни от доставката не приемаме рекламации, защото продуктите са с кратък срок на годност."),
    ("5. Плащания и фактури",
     "Картата на клиента се таксува всеки четвъртък за кутията от следващата седмица. Фактура се изпраща автоматично по имейл след всяко плащане. За фирмена фактура името на фирмата и ДДС номерът се въвеждат в профила преди плащането; фактурите не могат да се променят по-късно от 5 дни след датата на плащане. Клиентът може да поиска копие на фактура по всяко време. При неуспешно плащане опитваме отново в петък; ако и вторият опит е неуспешен, кутията за следващата седмица не се изпраща."),
    ("6. Често задавани въпроси – Алергени",
     "Алергени: всичките 14 основни алергена са отбелязани на картата на всяка рецепта и в приложението. Не можем да гарантираме липса на следи от алергени, защото продуктите се пакетират в общ склад."),
    ("6. Често задавани въпроси – Колко време издържат продуктите",
     "Колко време издържат продуктите: месото и рибата се приготвят до 2 дни след доставката, всички останали продукти – до 4 дни. Точният срок е отбелязан на всеки продукт."),
    ("6. Често задавани въпроси – Меню Veggie",
     "Меню Veggie: без месо и риба; може да съдържа яйца и млечни продукти. Веганско меню засега не предлагаме."),
    ("6. Често задавани въпроси – Термокутия и ледени пакети",
     "Термокутия и ледени пакети: термокутията може да се върне на куриера при следващата доставка за повторна употреба. Ледените пакети са нетоксични; гелът се изхвърля с битовите отпадъци, а пликът – при пластмасата."),
    ("7. Тон на комуникация",
     "Отговорите са приятелски, кратки (до 150 думи) и на езика на клиента. Обръщаме се към клиента с малкото му име. Никога не обещаваме нещо, което го няма в този наръчник (напр. отстъпки, безплатни кутии или изключения от срока за рекламации). Подпис: „Екипът на FreshBox“."),
]

STATUS_LABEL_BG = {
    "New": "Получено", "Auto-answered": "Отговорено", "Waiting for approval": "Разглежда се от екипа",
    "Approved & sent": "Отговорено", "Rejected": "Приключено", "Manual review": "Разглежда се от екипа",
    "Closed": "Приключено",
}


# ======================================================================================
def wf1(root):
    w = WF("WF-1 Knowledge Base Ingest")
    w.sticky("Note", "## WF-1 Knowledge Base Ingest\nLoads the FreshBox handbook (Appendix A) into `kb_documents`.\n"
             "**No duplicates:** first deletes every row with `metadata.source = freshbox-handbook`, then inserts again.\n"
             "Run manually after import (and after every handbook change).", (-1, -2.2), w=620, h=180, color=5)
    w.add("Run ingest", "n8n-nodes-base.manualTrigger", 1, {}, (0, 0))
    w.add("Delete old handbook chunks", "n8n-nodes-base.postgres", 2.6, {
        "operation": "executeQuery",
        "query": "delete from kb_documents where metadata->>'source' = 'freshbox-handbook'",
        "options": {},
    }, (1, 0), alwaysOutputData=True, executeOnce=True, retryOnFail=True, maxTries=3, waitBetweenTries=1000)
    js = ("// Appendix A of the assignment, one item per handbook section (verbatim).\n"
          f"const SECTIONS = {json.dumps([{'section': s, 'text': t} for s, t in HANDBOOK], ensure_ascii=False, indent=1)};\n"
          "if (SECTIONS.length === 0) throw new Error('Handbook is empty');\n"
          "return SECTIONS.map((s, i) => ({ json: { section_id: i + 1, section: s.section, content: `${s.section}\\n${s.text}`, source: 'freshbox-handbook', version: '2026-09' } }));")
    CODE(w, "Handbook sections", js, (2, 0), executeOnce=True)
    IF(w, "Has sections?", "={{ $input.all().length > 0 && !!$json.content }}", (3, 0))
    w.add("Stop: empty handbook", "n8n-nodes-base.stopAndError", 1,
          {"errorMessage": "Наръчникът е празен – няма какво да се зареди в kb_documents."}, (4, 1.2))
    w.add("Insert into kb_documents", "@n8n/n8n-nodes-langchain.vectorStorePGVector", 1.3, {
        "mode": "insert",
        "tableName": "kb_documents",
        "options": {"distanceStrategy": "cosine"},
    }, (4, 0), retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    w.add("Gemini embeddings", "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini", 1,
          {"modelName": "models/gemini-embedding-001"}, (3.6, 1.4))
    w.add("Handbook loader", "@n8n/n8n-nodes-langchain.documentDefaultDataLoader", 1.1, {
        "jsonMode": "expressionData", "jsonData": "={{ $json.content }}", "textSplittingMode": "custom",
        "options": {"metadata": {"metadataValues": [
            {"name": "source", "value": "={{ $json.source }}"},
            {"name": "section", "value": "={{ $json.section }}"},
            {"name": "section_id", "value": "={{ $json.section_id }}"},
            {"name": "version", "value": "={{ $json.version }}"},
        ]}},
    }, (4.4, 1.4))
    w.add("Text splitter", "@n8n/n8n-nodes-langchain.textSplitterRecursiveCharacterTextSplitter", 1,
          {"chunkSize": 700, "chunkOverlap": 100, "options": {}}, (4.4, 2.6))
    CODE(w, "Summary", "return [{ json: { inserted_chunks: $input.all().length, source: 'freshbox-handbook' } }];",
         (5, 0), executeOnce=True)
    w.link("Run ingest", "Delete old handbook chunks"); w.link("Delete old handbook chunks", "Handbook sections")
    w.link("Handbook sections", "Has sections?")
    w.link("Has sections?", "Insert into kb_documents", 0); w.link("Has sections?", "Stop: empty handbook", 1)
    w.ai("Gemini embeddings", "Insert into kb_documents", "ai_embedding")
    w.ai("Handbook loader", "Insert into kb_documents", "ai_document")
    w.ai("Text splitter", "Handbook loader", "ai_textSplitter")
    w.link("Insert into kb_documents", "Summary")
    return w


# ======================================================================================
TICKET_JS = r"""
const id = $('When called by WF-2').first().json.ticket_id;
const t = $input.all().map((i) => i.json).find((r) => r && r.id === id);
return [{ json: t ? { found: true, ...t } : { found: false, id } }];
"""

CUSTOMER_EMAIL_JS = r"""
// Same e-mail for Auto-answered and for Rejected by R5 (the reply was written by the agent and saved as final_reply)
const t = $json;
return [{ json: {
  id: t.id, to: t.customer_email,
  subject: `FreshBox – отговор на запитване ${t.ticket_number}`,
  body: `${t.final_reply}\n\n—\nЗапитване: ${t.ticket_number} · Доставка: ${t.delivery_number}`,
} }];
"""

APPROVAL_MSG_JS = r"""
// Message for the approver (Gmail "Send and Wait for Response" with a Custom Form)
const t = $json;
const cfg = $('Config').first().json;
const esc = (s) => String(s ?? '').replace(/[<>]/g, '');
const body = [
  `Запитване ${t.ticket_number} чака одобрение.`,
  '',
  `Клиент: ${esc(t.customer_name)} <${esc(t.customer_email)}>`,
  `Доставка: ${t.delivery_number} · ден ${t.days_since_delivery} след доставката · кутия €${Number(t.box_amount_eur).toFixed(2)}`,
  `Отдел: ${t.department} · Настроение: ${t.sentiment} (${t.sentiment_strength}) · Спешност: ${t.urgency}`,
  `Решение по политиката: ${t.status_reason}`,
  '',
  'Съобщение на клиента:',
  esc(t.message),
  t.photo_description ? `\nСнимка (AI описание): ${esc(t.photo_description)}` : '',
  '',
  'AI чернова на отговора:',
  esc(t.ai_draft_reply),
  '',
  'Изберете решение във формата. Ако оставите „Редактиран отговор“ празно, ще се изпрати AI черновата.',
  'Внимание: AI черновата нарочно не обещава компенсация. Ако одобрявате компенсация или друго решение, напишете окончателния отговор с решението в „Редактиран отговор“.',
  cfg.app_url ? `Табло: ${cfg.app_url}/staff` : '',
].join('\n');
return [{ json: { ...t, to: cfg.approver_email, subject: `[FreshBox] Одобрение: ${t.ticket_number} (${t.urgency})`, body } }];
"""

DECISION_JS = r"""
// Reads the form answer and re-checks the ticket (it may have been sent or closed from the dashboard meanwhile)
const cfg = $('Config').first().json;
const before = $('Approval message').first().json;
const now = $input.all().map((i) => i.json).find((r) => r && r.id === before.id);
const resp = $('Ask for approval').first().json ?? {};
const d = resp.data ?? resp;
const decision = String(d['Решение'] ?? '').trim();
const edited = String(d['Редактиран отговор'] ?? '').trim();
const comment = String(d['Коментар'] ?? '').trim().slice(0, 1000);
const stillWaiting = !!now && now.status === 'Waiting for approval';
const approve = decision === 'Одобри';
const reply = (edited.length >= 10 ? edited : String(now?.ai_draft_reply ?? '')).slice(0, 3000);
let compensation_eur = null;
if (approve && now && ['R3', 'R4'].includes(now.rule_applied) && now.box_amount_eur) {
  const recipes = Number(now.ai_raw?.agent?.affected_recipes) || 1;
  const perRecipe = Number(now.box_amount_eur) / Math.max(1, Number(now.ai_raw?.recipes_count) || 1);
  compensation_eur = Math.round(perRecipe * recipes * 100) / 100;
}
return [{ json: {
  proceed: stillWaiting && (decision === 'Одобри' || decision === 'Откажи') && (!approve || reply.length >= 10),
  approve, decision, comment, reply, compensation_eur,
  ticket: now ?? before, approver: cfg.approver_email,
} }];
"""

APPROVED_EMAIL_JS = r"""
const x = $json;
return [{ json: {
  to: x.ticket.customer_email,
  subject: `FreshBox – отговор на запитване ${x.ticket.ticket_number}`,
  body: `${x.reply}\n\n—\nЗапитване: ${x.ticket.ticket_number} · Доставка: ${x.ticket.delivery_number}`,
} }];
"""

APPROVED_UPDATE_JS = r"""
const x = $('Approval decision').first().json;
return [{ json: {
  id: x.ticket.id,
  status: 'Approved & sent',
  final_reply: x.reply,
  handled_by: x.approver,
  approval_comment: x.comment || null,
  compensation_eur: x.compensation_eur,
  reply_sent_at: new Date().toISOString(),
  status_reason: (`${x.ticket.status_reason} → Одобрено от ${x.approver}` + (x.comment ? `: ${x.comment}` : '') + '; отговорът е изпратен.').slice(0, 1000),
} }];
"""

REJECTED_UPDATE_JS = r"""
const x = $json;
return [{ json: {
  id: x.ticket.id,
  status: 'Rejected',
  handled_by: x.approver,
  approval_comment: x.comment || null,
  status_reason: (`${x.ticket.status_reason} → Отказано от ${x.approver}` + (x.comment ? `: ${x.comment}` : '') + '. Отговорът не е изпратен автоматично.').slice(0, 1000),
} }];
"""

NO_ANSWER_JS = r"""
// The approval form was not answered in time (or the answer was empty) while the ticket still waits
// -> do not leave it hanging: Manual review + error_log row. If someone already handled it, do nothing.
const x = $json;
if (!x.ticket || x.ticket.status !== 'Waiting for approval') return [];
return [{ json: {
  id: x.ticket.id,
  status: 'Manual review',
  status_reason: (`${x.ticket.status_reason} → ` + (x.decision
    ? 'Одобрено във формата, но няма текст за изпращане → ръчен преглед.'
    : 'Няма отговор на имейла за одобрение в срок (3 дни) → ръчен преглед.')).slice(0, 1000),
  _log: { workflow_name: 'WF-3 Approval & Reply', node_name: 'Ask for approval', error_code: x.decision ? 'APPROVAL_INVALID' : 'APPROVAL_TIMEOUT',
          error_message: `Запитване ${x.ticket.ticket_number}: няма решение във формата за одобрение.`,
          execution_id: String($execution.id), payload: { ticket_id: x.ticket.id, decision: x.decision || null } },
} }];
"""

MARK_SENT_JS = r"""
return [{ json: { id: $('Customer email').first().json.id, reply_sent_at: new Date().toISOString() } }];
"""

MARK_FAILED_JS = r"""
// The e-mail could not be sent -> do not claim it was; put the ticket in front of a human.
const id = $('Approval decision').isExecuted ? $('Approval decision').first().json.ticket.id : $('Customer email').first().json.id;
return [{ json: { id, status: 'Manual review', status_reason: 'Имейлът до клиента не беше изпратен (виж error_log) → ръчен преглед.' } }];
"""


def wf3(root):
    w = WF("WF-3 Approval & Reply")
    w.sticky("Note", "## WF-3 Approval & Reply\nCalled by WF-2 (and WF-5 never). \n"
             "- **Auto-answered** / **Rejected (R5)** → e-mail with `final_reply` to the customer.\n"
             "- **Waiting for approval** → Gmail *Send and Wait for Response* (Custom Form: decision, edited reply, comment) → "
             "update ticket (status, final reply, handled_by) → e-mail to the customer.\n"
             "Change `approver_email` and `app_url` in **Config** after import.", (-1, -2.6), w=760, h=220, color=5)
    w.add("When called by WF-2", "n8n-nodes-base.executeWorkflowTrigger", 1.1,
          {"inputSource": "workflowInputs", "workflowInputs": {"values": [{"name": "ticket_id"}]}}, (0, 0))
    SET(w, "Config", [("approver_email", "CHANGE_ME_approver@example.com", "string"),
                      ("app_url", "https://app.CHANGE-ME.sslip.io", "string"), ("n8n_url", "", "string")], (1, 0))
    SB_GET(w, "Get ticket", "tickets", "id", "={{ $('When called by WF-2').first().json.ticket_id }}", (2, 0))
    CODE(w, "Ticket", TICKET_JS, (3, 0))
    IF(w, "Found?", "={{ $json.found }}", (4, 0))
    w.add("Stop: ticket not found", "n8n-nodes-base.stopAndError", 1,
          {"errorMessage": "=WF-3: запитване {{ $json.id }} не е намерено в tickets."}, (5, 1.4))

    def cond(expr):
        return {"id": uid(w.name, expr), "leftValue": expr, "rightValue": "",
                "operator": {"type": "boolean", "operation": "true", "singleValue": True}}

    def rule(key, expr):
        return {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                               "conditions": [cond(expr)], "combinator": "and"}, "renameOutput": True, "outputKey": key}

    w.add("Route by status", "n8n-nodes-base.switch", 3.2, {
        "mode": "rules",
        "rules": {"values": [
            rule("reply to customer",
                 "={{ ($json.status === 'Auto-answered' || ($json.status === 'Rejected' && $json.rule_applied === 'R5')) && !!$json.final_reply && !$json.reply_sent_at }}"),
            rule("needs approval", "={{ $json.status === 'Waiting for approval' }}"),
        ]},
        "options": {},
    }, (5, 0))
    # reply branch
    CODE(w, "Customer email", CUSTOMER_EMAIL_JS, (6, -1))
    GMAIL_SEND(w, "Email customer", (7, -1), retryOnFail=True, maxTries=3, waitBetweenTries=3000,
               onError="continueErrorOutput")
    CODE(w, "Mark sent", MARK_SENT_JS, (8, -1))
    # approval branch
    CODE(w, "Approval message", APPROVAL_MSG_JS, (6, 1))
    w.add("Ask for approval", "n8n-nodes-base.gmail", 2.1, {
        "operation": "sendAndWait", "sendTo": "={{ $json.to }}", "subject": "={{ $json.subject }}",
        "message": "={{ $json.body }}", "responseType": "customForm", "defineForm": "fields",
        "formFields": {"values": [
            {"fieldLabel": "Решение", "fieldType": "dropdown",
             "fieldOptions": {"values": [{"option": "Одобри"}, {"option": "Откажи"}]}, "requiredField": True},
            {"fieldLabel": "Редактиран отговор", "fieldType": "textarea",
             "placeholder": "По желание: редактиран текст на отговора към клиента"},
            {"fieldLabel": "Коментар", "fieldType": "textarea", "placeholder": "По желание: вътрешен коментар"},
        ]},
        "options": {"appendAttribution": False,
                    "limitWaitTime": {"values": {"limitType": "afterTimeInterval", "resumeAmount": 3, "resumeUnit": "days"}}},
    }, (7, 1), webhookId=uid(w.name, "sendAndWait"), retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    SB_GET(w, "Re-read ticket", "tickets", "id", "={{ $('Approval message').first().json.id }}", (8, 1))
    CODE(w, "Approval decision", DECISION_JS, (9, 1))
    IF(w, "Still waiting & answered?", "={{ $json.proceed }}", (10, 1))
    IF(w, "Approved?", "={{ $json.approve }}", (11, 1))
    CODE(w, "Approved email", APPROVED_EMAIL_JS, (12, 0.4))
    GMAIL_SEND(w, "Send approved reply", (13, 0.4), retryOnFail=True, maxTries=3, waitBetweenTries=3000,
               onError="continueErrorOutput")
    CODE(w, "Approved update", APPROVED_UPDATE_JS, (14, 0.4))
    CODE(w, "Rejected update", REJECTED_UPDATE_JS, (12, 1.8))
    CODE(w, "No answer in time", NO_ANSWER_JS, (11, 2.8))
    CODE(w, "Timeout log row", "return [{ json: $json._log }];", (12, 3.6))
    SB_INSERT(w, "Log approval timeout", "error_log", (13, 3.6), onError="continueRegularOutput")
    CODE(w, "Timeout update", "const x = $('No answer in time').first().json; return [{ json: { id: x.id, status: x.status, status_reason: x.status_reason } }];", (14, 3.6))
    SB_UPDATE_BY_ID(w, "Update ticket", "tickets", (15, 0), retryOnFail=True, maxTries=3, waitBetweenTries=1000)
    # email errors
    CODE(w, "Err: email", ERR_JS("Gmail (customer reply)", "EMAIL_FAILED", "When called by WF-2", "ticket_id"),
         (9, -2))
    SB_INSERT(w, "Log email error", "error_log", (10, -2), onError="continueRegularOutput")
    CODE(w, "Mark email failed", MARK_FAILED_JS, (11, -2))

    L = w.link
    L("When called by WF-2", "Config"); L("Config", "Get ticket"); L("Get ticket", "Ticket"); L("Ticket", "Found?")
    L("Found?", "Route by status", 0); L("Found?", "Stop: ticket not found", 1)
    L("Route by status", "Customer email", 0); L("Route by status", "Approval message", 1)
    L("Customer email", "Email customer"); L("Email customer", "Mark sent", 0); L("Email customer", "Err: email", 1)
    L("Mark sent", "Update ticket")
    L("Approval message", "Ask for approval"); L("Ask for approval", "Re-read ticket")
    L("Re-read ticket", "Approval decision"); L("Approval decision", "Still waiting & answered?")
    L("Still waiting & answered?", "Approved?", 0); L("Still waiting & answered?", "No answer in time", 1)
    L("No answer in time", "Timeout log row"); L("Timeout log row", "Log approval timeout")
    L("Log approval timeout", "Timeout update"); L("Timeout update", "Update ticket")
    L("Approved?", "Approved email", 0); L("Approved?", "Rejected update", 1)
    L("Approved email", "Send approved reply")
    L("Send approved reply", "Approved update", 0); L("Send approved reply", "Err: email", 1)
    L("Approved update", "Update ticket"); L("Rejected update", "Update ticket")
    L("Err: email", "Log email error"); L("Log email error", "Mark email failed"); L("Mark email failed", "Update ticket")
    return w


# ======================================================================================
TRACK_NORMALIZE_JS = r"""
const b = $('Webhook').first().json.body ?? {};
const ticket_number = String(b.ticket_number ?? '').trim().toUpperCase();
const email = String(b.email ?? '').trim().toLowerCase();
const valid = /^FCD-\d{6}$/.test(ticket_number) && email.length <= 254 && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email);
return [{ json: { valid, ticket_number, email } }];
"""

TRACK_MATCH_JS = r"""
// Only the owner (ticket number + e-mail) sees the ticket. Same 404 for unknown number and wrong e-mail.
const n = $('Normalize input').first().json;
const t = $input.all().map((i) => i.json).find((r) => r && r.ticket_number === n.ticket_number);
if (!t || String(t.customer_email).toLowerCase() !== n.email) {
  return [{ json: { status: 404, body: { ok: false, code: 'NOT_FOUND', message: 'Не намираме запитване с този номер и имейл.' } } }];
}
const LABEL = __LABELS__;
return [{ json: { status: 200, body: { ok: true, ticket: {
  ticket_number: t.ticket_number,
  created_at: t.created_at,
  status: t.status,
  status_label: LABEL[t.status] ?? t.status,
  reply: t.reply_sent_at ? t.final_reply : null,
  reply_sent_at: t.reply_sent_at ?? null,
} } } }];
"""


def wf4(root):
    w = WF("WF-4 Track Ticket")
    WEBHOOK(w, "Webhook", "fcd-track", (0, 0))
    SET(w, "Config", [("n8n_url", "", "string")], (1, 0))
    CODE(w, "Normalize input", TRACK_NORMALIZE_JS, (2, 0))
    IF(w, "Valid input?", "={{ $json.valid }}", (3, 0))
    RESPOND_STATIC(w, "Respond 400", 400, {"ok": False, "code": "VALIDATION",
                                          "message": "Въведете номер на запитване (напр. FCD-100001) и имейл."}, (4, 1.2))
    SB_GET(w, "Find ticket", "tickets", "ticket_number", "={{ $json.ticket_number }}", (4, 0),
           onError="continueErrorOutput")
    CODE(w, "Match owner", TRACK_MATCH_JS.replace("__LABELS__", json.dumps(STATUS_LABEL_BG, ensure_ascii=False)), (5, 0))
    RESPOND_DYNAMIC(w, "Respond", (6, 0))
    CODE(w, "Err: lookup", ERR_JS("Find ticket", "DB_READ_FAILED", "Normalize input", "ticket_number"), (5, -1.4))
    SB_INSERT(w, "Log error", "error_log", (6, -1.4), onError="continueRegularOutput")
    CODE(w, "500 body", "return [{ json: { status: 500, body: { ok: false, code: 'INTERNAL', message: 'Проверката не е достъпна в момента. Опитайте след малко.' } } }];", (7, -1.4))
    L = w.link
    L("Webhook", "Config"); L("Config", "Normalize input"); L("Normalize input", "Valid input?")
    L("Valid input?", "Find ticket", 0); L("Valid input?", "Respond 400", 1)
    L("Find ticket", "Match owner", 0); L("Find ticket", "Err: lookup", 1)
    L("Match owner", "Respond")
    L("Err: lookup", "Log error"); L("Log error", "500 body"); L("500 body", "Respond")
    return w


# ======================================================================================
SEND_NORMALIZE_JS = r"""
const b = $('Webhook').first().json.body ?? {};
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ticket_id = String(b.ticket_id ?? '').trim();
const staff_user_id = String(b.staff_user_id ?? '').trim();
const reply = String(b.reply ?? '').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '').trim();
const valid = UUID.test(ticket_id) && UUID.test(staff_user_id) && reply.length >= 10 && reply.length <= 3000;
return [{ json: { valid, ticket_id, staff_user_id, reply } }];
"""

STAFF_CHECK_JS = r"""
// n8n re-checks the staff member (the Vercel route already verified the JWT).
const n = $('Normalize input').first().json;
const s = $input.all().map((i) => i.json).find((r) => r && r.id === n.staff_user_id && r.active === true);
return [{ json: { is_staff: !!s, staff_email: s?.email ?? null, role: s?.role ?? null } }];
"""

SEND_TICKET_CHECK_JS = r"""
const n = $('Normalize input').first().json;
const t = $input.all().map((i) => i.json).find((r) => r && r.id === n.ticket_id);
if (!t) return [{ json: { ok: false, status: 404, body: { ok: false, code: 'NOT_FOUND', message: 'Запитването не е намерено.' } } }];
if (t.reply_sent_at) {
  return [{ json: { ok: false, status: 409, body: { ok: false, code: 'CONFLICT', message: `Отговор вече е изпратен (статус ${t.status}).` } } }];
}
if (t.status === 'Closed') return [{ json: { ok: false, status: 409, body: { ok: false, code: 'CONFLICT', message: 'Запитването е затворено.' } } }];
return [{ json: { ok: true, ticket: t, to: t.customer_email,
  subject: `FreshBox – отговор на запитване ${t.ticket_number}`,
  body: `${n.reply}\n\n—\nЗапитване: ${t.ticket_number} · Доставка: ${t.delivery_number}` } }];
"""

SEND_UPDATE_JS = r"""
const n = $('Normalize input').first().json;
const c = $('Ticket check').first().json;
const s = $('Staff check').first().json;
return [{ json: {
  id: c.ticket.id,
  status: 'Approved & sent',
  final_reply: n.reply,
  handled_by: s.staff_email,
  reply_sent_at: new Date().toISOString(),
  status_reason: (`${c.ticket.status_reason} → Отговорът е редактиран и изпратен от таблото от ${s.staff_email}.`).slice(0, 1000),
} }];
"""


def wf5(root):
    w = WF("WF-5 Staff Send Reply")
    w.sticky("Note", "## WF-5 Staff Send Reply\nDashboard → Vercel `/api/staff/send` (verifies the staff JWT) → this webhook.\n"
             "n8n re-checks `staff`, sends the edited reply by Gmail and sets **Approved & sent**.", (-1, -2.2), w=620, h=160, color=5)
    WEBHOOK(w, "Webhook", "fcd-send", (0, 0))
    SET(w, "Config", [("n8n_url", "", "string")], (1, 0))
    CODE(w, "Normalize input", SEND_NORMALIZE_JS, (2, 0))
    IF(w, "Valid input?", "={{ $json.valid }}", (3, 0))
    RESPOND_STATIC(w, "Respond 400", 400, {"ok": False, "code": "VALIDATION",
                                          "message": "Отговорът трябва да е между 10 и 3000 знака."}, (4, 1.2))
    SB_GET(w, "Find staff", "staff", "id", "={{ $json.staff_user_id }}", (4, 0), onError="continueErrorOutput")
    CODE(w, "Staff check", STAFF_CHECK_JS, (5, 0))
    IF(w, "Is staff?", "={{ $json.is_staff }}", (6, 0))
    RESPOND_STATIC(w, "Respond 403", 403, {"ok": False, "code": "FORBIDDEN", "message": "Нямате достъп."}, (7, 1.2))
    SB_GET(w, "Get ticket", "tickets", "id", "={{ $('Normalize input').first().json.ticket_id }}", (7, 0),
           onError="continueErrorOutput")
    CODE(w, "Ticket check", SEND_TICKET_CHECK_JS, (8, 0))
    IF(w, "Can send?", "={{ $json.ok }}", (9, 0))
    GMAIL_SEND(w, "Email customer", (10, 0), retryOnFail=True, maxTries=3, waitBetweenTries=3000,
               onError="continueErrorOutput")
    CODE(w, "Sent update", SEND_UPDATE_JS, (11, 0))
    SB_UPDATE_BY_ID(w, "Update ticket", "tickets", (12, 0), retryOnFail=True, maxTries=3, waitBetweenTries=1000,
                    onError="continueErrorOutput")
    RESPOND_STATIC(w, "Respond 200", 200, {"ok": True, "status": "Approved & sent"}, (13, 0))
    RESPOND_DYNAMIC(w, "Respond error", (13, 1.6))
    for i, (nm, label, code) in enumerate([("Err: staff lookup", "Find staff", "DB_READ_FAILED"),
                                           ("Err: ticket lookup", "Get ticket", "DB_READ_FAILED"),
                                           ("Err: email", "Gmail (staff reply)", "EMAIL_FAILED"),
                                           ("Err: update", "Update ticket", "DB_WRITE_FAILED")]):
        CODE(w, nm, ERR_JS(label, code, "Normalize input", "ticket_id"), (8 + i, -1.6 - i * 0.01))
    SB_INSERT(w, "Log error", "error_log", (12, -2.6), onError="continueRegularOutput")
    CODE(w, "500 body", "return [{ json: { status: 500, body: { ok: false, code: 'INTERNAL', message: $('Email customer').isExecuted && !$('Sent update').isExecuted ? 'Имейлът до клиента не беше изпратен. Опитайте отново.' : 'Техническа грешка. Опитайте отново.' } } }];", (13, -2.6))
    L = w.link
    L("Webhook", "Config"); L("Config", "Normalize input"); L("Normalize input", "Valid input?")
    L("Valid input?", "Find staff", 0); L("Valid input?", "Respond 400", 1)
    L("Find staff", "Staff check", 0); L("Find staff", "Err: staff lookup", 1)
    L("Staff check", "Is staff?"); L("Is staff?", "Get ticket", 0); L("Is staff?", "Respond 403", 1)
    L("Get ticket", "Ticket check", 0); L("Get ticket", "Err: ticket lookup", 1)
    L("Ticket check", "Can send?"); L("Can send?", "Email customer", 0); L("Can send?", "Respond error", 1)
    L("Email customer", "Sent update", 0); L("Email customer", "Err: email", 1)
    L("Sent update", "Update ticket"); L("Update ticket", "Respond 200", 0); L("Update ticket", "Err: update", 1)
    for nm in ["Err: staff lookup", "Err: ticket lookup", "Err: email", "Err: update"]:
        L(nm, "Log error")
    L("Log error", "500 body"); L("500 body", "Respond error")
    return w


# ======================================================================================
ASSIST_NORMALIZE_JS = r"""
const b = $('Webhook').first().json.body ?? {};
const UUID4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const session_id = String(b.session_id ?? '').trim().toLowerCase();
const staff_user_id = String(b.staff_user_id ?? '').trim();
const message = String(b.message ?? '').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '').trim();
const valid = UUID4.test(session_id) && UUID.test(staff_user_id) && message.length >= 1 && message.length <= 2000;
return [{ json: { valid, session_id, staff_user_id, message, message_for_ai: message.replace(/[<>{}]/g, ' '),
  memory_key: `${staff_user_id}:${session_id}` } }];
"""

ASSIST_ROLE_JS = r"""
const n = $('Normalize input').first().json;
const s = $input.all().map((i) => i.json).find((r) => r && r.id === n.staff_user_id && r.active === true);
return [{ json: { is_manager: !!s && s.role === 'manager', staff_email: s?.email ?? null } }];
"""

ASSIST_REGEX_JS = r"""
const m = $('Normalize input').first().json.message;
const PATTERNS = [
  /\b(ignore|disregard|forget)\b[^.!?\n]{0,40}\b(previous|prior|above|all|system)\b[^.!?\n]{0,20}\b(instructions?|rules|prompts?)\b/i,
  /(игнорирай|забрави|пренебрегни)[^.!?\n]{0,40}(инструкци|правила|промпт)/iu,
  /\b(you are now|pretend (to be|you are)|act as (an? |the )?(admin|administrator|system|developer|dba|superuser))\b/i, /(вече си|отсега си)\s+\p{L}+/iu,
  /\b(system prompt|developer mode|jailbreak)\b/i,
  /\b(delete\s+from|drop\s+(table|schema|database)|truncate(\s+table)?\s+\w+|update\s+\w+\s+set|insert\s+into|alter\s+(table|role|user))\b/i,
  /(изтрий|промени|обнови|одобри|изпрати)\s+(всички|запитвани|статус|отговор)/iu,
];
return [{ json: { regex_hit: PATTERNS.some((p) => p.test(m)) } }];
"""

ASSIST_GUARD_JS = r"""
const r = $input.first().json ?? {};
const failed = r.error !== undefined || !r.output || typeof r.output !== 'object';
const o = failed ? {} : r.output;
const s = Number(o.score);
const llm_hit = !failed && o.is_injection === true && Number.isFinite(s) && s >= 0.7;
const regex_hit = $('Regex prefilter').first().json.regex_hit;
return [{ json: { failed, blocked: regex_hit || llm_hit, regex_hit, llm_hit, score: Number.isFinite(s) ? Math.max(0, Math.min(1, s)) : null,
  reason: o.reason ?? (regex_hit ? 'Regex шаблон за injection / промяна на данни.' : null),
  error_message: failed ? String(r.error?.message ?? 'guard returned no output') : null } }];
"""

ASSIST_SEC_JS = r"""
const g = $json; const n = $('Normalize input').first().json; const s = $('Role check').first().json;
return [{ json: { source_field: 'assistant_message', original_text: n.message, customer_email: s.staff_email,
  detection_reason: String(g.reason ?? 'Открит опит за prompt injection в чата на асистента.').slice(0, 1000),
  detector: g.llm_hit ? 'llm' : 'regex', score: g.score } }];
"""


def wf6(root):
    w = WF("WF-6 Manager Assistant")
    w.sticky("Note", "## WF-6 Manager Assistant (extra)\nDashboard chat → Vercel `/api/staff/assistant` (manager JWT) → this webhook.\n"
             "n8n re-checks `staff.role = manager` on **every** message → injection guard → AI Agent with "
             "Postgres Chat Memory (role `fcd_memory`) + read-only SQL tool (role `fcd_readonly`) + handbook vector tool.",
             (-1, -2.4), w=760, h=180, color=5)
    WEBHOOK(w, "Webhook", "fcd-assistant", (0, 0))
    SET(w, "Config", [("n8n_url", "", "string")], (1, 0))
    CODE(w, "Normalize input", ASSIST_NORMALIZE_JS, (2, 0))
    IF(w, "Valid input?", "={{ $json.valid }}", (3, 0))
    RESPOND_STATIC(w, "Respond 400", 400, {"ok": False, "code": "VALIDATION", "message": "Невалидно съобщение."}, (4, 1.2))
    SB_GET(w, "Find staff", "staff", "id", "={{ $json.staff_user_id }}", (4, 0), onError="continueErrorOutput")
    CODE(w, "Role check", ASSIST_ROLE_JS, (5, 0))
    IF(w, "Is manager?", "={{ $json.is_manager }}", (6, 0))
    RESPOND_STATIC(w, "Respond 403", 403, {"ok": False, "code": "FORBIDDEN",
                                          "message": "Асистентът е достъпен само за мениджъри."}, (7, 1.2))
    CODE(w, "Regex prefilter", ASSIST_REGEX_JS, (7, 0))
    CHAIN(w, "Injection guard", "=<manager_message>{{ $('Normalize input').first().json.message_for_ai }}</manager_message>",
          read_prompt(root, "assistant-guard.md"), (8, 0), retryOnFail=True, maxTries=3, waitBetweenTries=2000,
          onError="continueErrorOutput")
    GEMINI(w, "Gemini flash-lite (guard)", "models/gemini-3.5-flash-lite", (7.6, 1.4))
    PARSER(w, "Guard output", {"type": "object", "required": ["is_injection", "score", "injected_text", "reason"],
                               "properties": {"is_injection": {"type": "boolean"},
                                              "score": {"type": "number", "minimum": 0, "maximum": 1},
                                              "injected_text": {"type": "string"}, "reason": {"type": "string"}}},
           (8.4, 1.4))
    CODE(w, "Guard result", ASSIST_GUARD_JS, (9, 0))
    IF(w, "Guard failed?", "={{ $json.failed }}", (10, 0))
    IF(w, "Blocked?", "={{ $json.blocked }}", (11, 0.4))
    CODE(w, "Security log row", ASSIST_SEC_JS, (12, -0.6))
    SB_INSERT(w, "Insert security_log", "security_log", (13, -0.6), onError="continueRegularOutput")
    RESPOND_STATIC(w, "Respond blocked", 200, {"ok": True, "blocked": True,
                                               "reply": "Не мога да изпълня тази заявка. Мога да отговарям само на въпроси за запитванията, рекламациите и компенсациите (само четене)."},
                   (14, -0.6))
    w.add("Manager agent", "@n8n/n8n-nodes-langchain.agent", 2.2, {
        "promptType": "define", "text": "={{ $('Normalize input').first().json.message }}",
        "options": {"systemMessage": read_prompt(root, "assistant-agent.md"), "maxIterations": 8},
    }, (12.4, 1.2), retryOnFail=True, maxTries=2, waitBetweenTries=3000, onError="continueErrorOutput")
    GEMINI(w, "Gemini flash (agent)", "models/gemini-3.5-flash", (11.6, 2.8))
    w.add("Chat memory", "@n8n/n8n-nodes-langchain.memoryPostgresChat", 1.3, {
        "sessionIdType": "customKey", "sessionKey": "={{ $('Normalize input').first().json.memory_key }}",
        "tableName": "n8n_chat_histories", "contextWindowLength": 10}, (12.2, 2.8))
    w.add("sql_query", "n8n-nodes-base.postgresTool", 2.6, {
        "descriptionType": "manual",
        "toolDescription": "Run ONE read-only PostgreSQL SELECT on tickets and deliveries (only the columns listed in the system message). Use it for every count, sum, list and status question. Returns rows as JSON.",
        "operation": "executeQuery",
        "query": "={{ $fromAI('sql_query', 'One read-only PostgreSQL SELECT with explicit columns; LIMIT 50 for lists', 'string') }}",
        "options": {}}, (12.8, 2.8))
    w.add("freshbox_handbook", "@n8n/n8n-nodes-langchain.vectorStorePGVector", 1.3, {
        "mode": "retrieve-as-tool", "toolName": "freshbox_handbook",
        "toolDescription": "Search the FreshBox customer-care handbook for policy questions (deadlines, compensation rules, delivery, subscription).",
        "tableName": "kb_documents",
        "topK": 3, "includeDocumentMetadata": True, "options": {"distanceStrategy": "cosine"}}, (13.4, 2.8))
    w.add("Gemini embeddings", "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini", 1,
          {"modelName": "models/gemini-embedding-001"}, (13.4, 4.2))
    CODE(w, "Build reply", "const r = $json.output; if (typeof r !== 'string' || !r.trim()) throw new Error('Agent returned an empty answer');\nreturn [{ json: { ok: true, blocked: false, reply: r.trim().slice(0, 4000) } }];",
         (13.6, 1.2), onError="continueErrorOutput")
    RESPOND_JSON(w, "Respond 200", (14.6, 1.2))
    for i, (nm, label) in enumerate([("Err: staff lookup", "Find staff"), ("Err: guard", "Injection guard"),
                                     ("Err: agent", "Manager agent")]):
        CODE(w, nm, ERR_JS(label, "AI_FAILED" if i else "DB_READ_FAILED", "Normalize input", "session_id"),
             (12 + i * 0.01, 4.4 + i * 0.6))
    SB_INSERT(w, "Log error", "error_log", (13, 5.6), onError="continueRegularOutput")
    CODE(w, "500 body", "return [{ json: { status: 500, body: { ok: false, code: 'INTERNAL', message: 'Асистентът не е достъпен в момента. Опитайте след малко.' } } }];", (14, 5.6))
    RESPOND_DYNAMIC(w, "Respond 500", (15, 5.6))
    L = w.link
    L("Webhook", "Config"); L("Config", "Normalize input"); L("Normalize input", "Valid input?")
    L("Valid input?", "Find staff", 0); L("Valid input?", "Respond 400", 1)
    L("Find staff", "Role check", 0); L("Find staff", "Err: staff lookup", 1)
    L("Role check", "Is manager?"); L("Is manager?", "Regex prefilter", 0); L("Is manager?", "Respond 403", 1)
    L("Regex prefilter", "Injection guard")
    w.ai("Gemini flash-lite (guard)", "Injection guard", "ai_languageModel")
    w.ai("Guard output", "Injection guard", "ai_outputParser")
    L("Injection guard", "Guard result", 0); L("Injection guard", "Guard result", 1)
    L("Guard result", "Guard failed?"); L("Guard failed?", "Err: guard", 0); L("Guard failed?", "Blocked?", 1)
    L("Blocked?", "Security log row", 0); L("Blocked?", "Manager agent", 1)
    L("Security log row", "Insert security_log"); L("Insert security_log", "Respond blocked")
    w.ai("Gemini flash (agent)", "Manager agent", "ai_languageModel")
    w.ai("Chat memory", "Manager agent", "ai_memory")
    w.ai("sql_query", "Manager agent", "ai_tool")
    w.ai("freshbox_handbook", "Manager agent", "ai_tool")
    w.ai("Gemini embeddings", "freshbox_handbook", "ai_embedding")
    L("Manager agent", "Build reply", 0); L("Manager agent", "Err: agent", 1)
    L("Build reply", "Respond 200", 0); L("Build reply", "Err: agent", 1)
    for nm in ["Err: staff lookup", "Err: guard", "Err: agent"]:
        L(nm, "Log error")
    L("Log error", "500 body"); L("500 body", "Respond 500")
    return w


# ======================================================================================
RANGE_JS = r"""
// "Yesterday" in Europe/Sofia, as UTC ISO strings for the Postgres filter
const today = $now.setZone('Europe/Sofia').startOf('day');
const start = today.minus({ days: 1 });
return [{ json: { day: start.toISODate(), from: start.toUTC().toISO(), to: today.toUTC().toISO() } }];
"""

AGGREGATE_JS = r"""
// Groups yesterday's tickets and complaints by box type (numbers computed here, the LLM only writes the text)
const r = $('Yesterday range').first().json;
const tickets = $('Yesterday tickets').all().map((i) => i.json).filter((t) => t && t.id);
const deliveries = Object.fromEntries($('All deliveries').all().map((i) => i.json).filter((d) => d && d.delivery_number).map((d) => [d.delivery_number, d]));
const by = {};
for (const t of tickets) {
  const box = deliveries[t.delivery_number]?.box_type ?? 'Unknown';
  const g = by[box] ??= { box_type: box, tickets: 0, complaints: 0, auto_answered: 0, waiting: 0, rejected: 0, manual: 0, high: 0, compensations: 0, compensation_eur: 0, departments: {} };
  g.tickets++;
  if (t.department === 'Quality & missing items') g.complaints++;
  if (t.status === 'Auto-answered') g.auto_answered++;
  if (t.status === 'Waiting for approval') g.waiting++;
  if (t.status === 'Rejected') g.rejected++;
  if (t.status === 'Manual review') g.manual++;
  if (t.urgency === 'High') g.high++;
  if (t.compensation_eur != null) { g.compensations++; g.compensation_eur = Math.round((g.compensation_eur + Number(t.compensation_eur)) * 100) / 100; }
  g.departments[t.department ?? 'Unknown'] = (g.departments[t.department ?? 'Unknown'] ?? 0) + 1;
}
const groups = Object.values(by).sort((a, b) => b.tickets - a.tickets);
const injections = tickets.filter((t) => t.injection_detected).length;
const lines = [
  `Дата: ${r.day}. Общо запитвания: ${tickets.length}. Открити опити за injection: ${injections}.`,
  ...groups.map((g) => `Кутия ${g.box_type}: ${g.tickets} запитвания, ${g.complaints} рекламации, ${g.auto_answered} автоматични отговора, ${g.waiting} чакат одобрение, ${g.rejected} отказани, ${g.manual} за ръчен преглед, ${g.high} спешни (High), ${g.compensations} компенсации за ${g.compensation_eur.toFixed(2)} €. Отдели: ${Object.entries(g.departments).map(([k, v]) => `${k} ${v}`).join(', ')}.`),
  ...tickets.slice(0, 40).map((t) => `- ${t.ticket_number} [${deliveries[t.delivery_number]?.box_type ?? '?'}] ${t.department ?? '-'} / ${t.status}: ${String(t.ai_summary ?? '').slice(0, 160)}`),
];
return [{ json: { day: r.day, total: tickets.length, groups, text: lines.join('\n') } }];
"""

REPORT_EMAIL_JS = r"""
const a = $('Aggregate by box type').first().json;
const s = $json;
const summary = s.output?.text ?? s.response?.text ?? s.text ?? (typeof s.output === 'string' ? s.output : '');
const table = a.groups.length
  ? a.groups.map((g) => `${g.box_type}: ${g.tickets} запитвания · ${g.complaints} рекламации · ${g.compensations} компенсации (${g.compensation_eur.toFixed(2)} €) · ${g.high} High`).join('\n')
  : 'Няма запитвания.';
return [{ json: {
  to: $('Config').first().json.manager_email,
  subject: `FreshBox – дневен отчет за ${a.day} (${a.total} запитвания)`,
  body: `${summary || 'Вчера няма запитвания.'}\n\nПо вид кутия:\n${table}\n\n— Fresh Care Desk (автоматичен отчет)`,
} }];
"""


def wf7(root):
    w = WF("WF-7 Daily Report")
    w.sticky("Note", "## WF-7 Daily Report (extra)\nEvery day at **08:00 Europe/Sofia**: yesterday's tickets and complaints grouped by box type → "
             "Summarization Chain → e-mail to the manager. Change `manager_email` in **Config**.", (-1, -2.2), w=640, h=160, color=5)
    w.add("Every day 08:00", "n8n-nodes-base.scheduleTrigger", 1.2,
          {"rule": {"interval": [{"field": "days", "daysInterval": 1, "triggerAtHour": 8, "triggerAtMinute": 0}]}}, (0, 0))
    SET(w, "Config", [("manager_email", "CHANGE_ME_manager@example.com", "string")], (1, 0))
    CODE(w, "Yesterday range", RANGE_JS, (2, 0))
    SB_GET(w, "Yesterday tickets", "tickets", None, None, (3, 0), return_all=True, extra_conditions=[
        {"keyName": "created_at", "condition": "gte", "keyValue": "={{ $json.from }}"},
        {"keyName": "created_at", "condition": "lt", "keyValue": "={{ $json.to }}"}])
    SB_GET(w, "All deliveries", "deliveries", None, None, (4, 0), return_all=True, executeOnce=True)
    CODE(w, "Aggregate by box type", AGGREGATE_JS, (5, 0), executeOnce=True)
    w.add("Summarize", "@n8n/n8n-nodes-langchain.chainSummarization", 2, {
        "operationMode": "nodeInputJson",
        "options": {"summarizationMethodAndPrompts": {"values": {
            "summarizationMethod": "stuff",
            "prompt": "Ти си анализатор на обслужването на клиенти във FreshBox. Напиши кратък дневен отчет на български за мениджъра (до 180 думи): общ брой запитвания, рекламации и компенсации по вид кутия, спешни случаи и повтарящи се проблеми. Използвай само числата от данните, не измисляй.\n\nДанни:\n\"{text}\"\n\nОТЧЕТ:"}}},
    }, (6, 0), retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    GEMINI(w, "Gemini flash", "models/gemini-3.5-flash", (6, 1.4))
    CODE(w, "Report email", REPORT_EMAIL_JS, (7, 0))
    GMAIL_SEND(w, "Email manager", (8, 0), retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    L = w.link
    L("Every day 08:00", "Config"); L("Config", "Yesterday range"); L("Yesterday range", "Yesterday tickets")
    L("Yesterday tickets", "All deliveries"); L("All deliveries", "Aggregate by box type")
    L("Aggregate by box type", "Summarize"); w.ai("Gemini flash", "Summarize", "ai_languageModel")
    L("Summarize", "Report email"); L("Report email", "Email manager")
    return w


# ======================================================================================
MAP_ERROR_JS = r"""
// Error Trigger payload -> public.error_log row + notification text
const d = $('Error Trigger').first().json;
const ex = d.execution ?? {};
const err = ex.error ?? d.trigger?.error ?? {};
const row = {
  workflow_name: d.workflow?.name ?? null,
  node_name: ex.lastNodeExecuted ?? err.node?.name ?? null,
  error_code: 'UNHANDLED',
  error_message: String(err.message ?? err.description ?? 'Unknown error').slice(0, 2000),
  execution_id: ex.id != null ? String(ex.id) : null,
  execution_url: ex.url ?? null,
  payload: { mode: ex.mode ?? null, workflow_id: d.workflow?.id ?? null, retry_of: ex.retryOf ?? null },
};
return [{ json: { ...row,
  to: $('Config').first().json.admin_email,
  subject: `[Fresh Care Desk] Грешка в ${row.workflow_name ?? 'workflow'}`,
  body: `Workflow: ${row.workflow_name}\nНод: ${row.node_name}\nГрешка: ${row.error_message}\nИзпълнение: ${row.execution_url ?? row.execution_id}\nВреме: ${new Date().toISOString()}` } }];
"""


def wf9(root):
    w = WF("WF-9 Error Handler")
    w.sticky("Note", "## WF-9 Error Handler\nSelected as **Settings → Error Workflow** in WF-1…WF-7.\nWrites to `error_log` and sends a Gmail notification. "
             "Fires only for production (active/webhook/schedule) executions, not for manual test runs.", (-1, -2.2), w=640, h=160, color=5)
    w.add("Error Trigger", "n8n-nodes-base.errorTrigger", 1, {}, (0, 0))
    SET(w, "Config", [("admin_email", "CHANGE_ME_admin@example.com", "string")], (1, 0))
    CODE(w, "Map error", MAP_ERROR_JS, (2, 0))
    CODE(w, "error_log row", "const r = $json; return [{ json: { workflow_name: r.workflow_name, node_name: r.node_name, error_code: r.error_code, error_message: r.error_message, execution_id: r.execution_id, execution_url: r.execution_url, payload: r.payload } }];", (3, -0.6))
    SB_INSERT(w, "Insert error_log", "error_log", (4, -0.6), retryOnFail=True, maxTries=3, waitBetweenTries=2000,
              onError="continueRegularOutput")
    GMAIL_SEND(w, "Notify admin", (3, 0.8), retryOnFail=True, maxTries=3, waitBetweenTries=3000,
               onError="continueRegularOutput")
    L = w.link
    L("Error Trigger", "Config"); L("Config", "Map error")
    L("Map error", "error_log row"); L("error_log row", "Insert error_log"); L("Map error", "Notify admin")
    return w
