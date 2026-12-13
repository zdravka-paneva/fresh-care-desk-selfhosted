"use client";

import { useState } from "react";
import { STAFF_SETTABLE_STATUSES, STATUS_BG, type Status, type Ticket } from "@/lib/shared";
import { fmtDateTime, fmtEur, postJson, type ApiError } from "@/lib/client/format";
import { Alert, Button } from "./ui";
import { DeptLabel, StatusBadge, UrgencyBadge } from "./badges";

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-3 gap-2 py-1.5 text-sm">
      <dt className="text-gray-500">{label}</dt>
      <dd className="col-span-2 text-gray-900">{children}</dd>
    </div>
  );
}

export default function TicketDetail({ ticket, onClose, onChanged }: { ticket: Ticket; onClose: () => void; onChanged: () => void }) {
  const photoUrl = ticket.photo_path ? `/api/staff/photo?path=${encodeURIComponent(ticket.photo_path)}` : null;
  const [statusDraft, setStatus] = useState<Status | null>(null);
  const status: Status = statusDraft ?? ticket.status;
  const [reply, setReply] = useState(ticket.final_reply ?? ticket.ai_draft_reply ?? "");
  const [busy, setBusy] = useState<"status" | "send" | null>(null);
  const [msg, setMsg] = useState<{ kind: "error" | "success"; text: string } | null>(null);


  async function saveStatus() {
    setBusy("status"); setMsg(null);
    const { data } = await postJson<{ ok: true } | ApiError>("/api/staff/status", { ticket_id: ticket.id, status });
    const error = !data.ok;
    setBusy(null);
    if (!error) { setStatus(null); onChanged(); }
    setMsg(error ? { kind: "error", text: "Статусът не беше запазен (нямате права или връзката прекъсна)." } : { kind: "success", text: "Статусът е запазен." });
  }

  async function send() {
    setBusy("send"); setMsg(null);
    const { data } = await postJson<{ ok: true } | ApiError>("/api/staff/send", { ticket_id: ticket.id, reply });
    setBusy(null);
    if (data.ok) onChanged();
    setMsg(data.ok ? { kind: "success", text: "Отговорът е изпратен на клиента. Статус: Одобрено и изпратено." } : { kind: "error", text: data.message });
  }

  const sent = !!ticket.reply_sent_at;
  const options = Array.from(new Set<Status>([ticket.status, ...STAFF_SETTABLE_STATUSES]));

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-start justify-between gap-3 border-b border-gray-200 p-4">
        <div>
          <div className="font-mono text-lg font-bold">{ticket.ticket_number}</div>
          <div className="mt-1 flex flex-wrap gap-1.5"><StatusBadge status={ticket.status} /><UrgencyBadge urgency={ticket.urgency} />
            {ticket.injection_detected && <span className="rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-semibold text-red-800">Injection</span>}
          </div>
        </div>
        <button onClick={onClose} className="rounded-lg px-3 py-2 text-sm text-gray-600 hover:bg-gray-100" aria-label="Затвори">✕</button>
      </div>
      <div className="min-h-0 flex-1 space-y-5 overflow-y-auto p-4">
        <section>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500">Съобщение на клиента</h3>
          <p className="whitespace-pre-wrap rounded-xl bg-gray-50 p-3 text-sm">{ticket.message}</p>
          {ticket.photo_path && (
            <div className="mt-2 rounded-xl border border-gray-200 p-2">
              {photoUrl ? (
                <a href={photoUrl} target="_blank" rel="noreferrer noopener">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={photoUrl} alt="Снимка от клиента" className="max-h-64 w-full rounded-lg object-contain" />
                </a>
              ) : <div className="p-4 text-center text-sm text-gray-400">Зареждане на снимката…</div>}
              {ticket.photo_description && <p className="mt-2 text-xs text-gray-600"><strong>AI описание:</strong> {ticket.photo_description}</p>}
            </div>
          )}
        </section>
        <section>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500">AI анализ</h3>
          <dl className="divide-y divide-gray-100">
            <Row label="Резюме">{ticket.ai_summary ?? "—"}</Row>
            <Row label="Отдел"><DeptLabel d={ticket.department} /></Row>
            <Row label="Настроение">{ticket.sentiment ?? "—"} {ticket.sentiment_strength !== null && `(сила ${ticket.sentiment_strength}, увереност ${ticket.sentiment_confidence ?? "—"})`}</Row>
            <Row label="Език">{ticket.language ?? "—"}</Row>
            <Row label="Иска компенсация">{ticket.compensation_requested ? "да" : "не"}</Row>
            <Row label="Отговор в наръчника">{ticket.answer_found_in_kb === null ? "—" : ticket.answer_found_in_kb ? "да" : "не"}</Row>
          </dl>
        </section>
        <section>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500">Решение по политиката</h3>
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
            <div className="font-semibold">{ticket.rule_applied ?? "—"} → {STATUS_BG[ticket.status]}</div>
            <div className="mt-1 text-gray-700">{ticket.status_reason}</div>
          </div>
          <dl className="mt-2 divide-y divide-gray-100">
            <Row label="Клиент">{ticket.customer_name} · {ticket.customer_email}</Row>
            <Row label="Доставка">{ticket.delivery_number} · ден {ticket.days_since_delivery ?? "—"} · кутия {fmtEur(ticket.box_amount_eur)}</Row>
            <Row label="Компенсация">{fmtEur(ticket.compensation_eur)}</Row>
            <Row label="Обработено от">{ticket.handled_by ?? "—"}</Row>
            {ticket.approval_comment && <Row label="Коментар">{ticket.approval_comment}</Row>}
            <Row label="Създадено">{fmtDateTime(ticket.created_at)}</Row>
            <Row label="Изпратен отговор">{fmtDateTime(ticket.reply_sent_at)}</Row>
          </dl>
        </section>
        {ticket.ai_draft_reply && (
          <section>
            <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500">AI чернова</h3>
            <p className="whitespace-pre-wrap rounded-xl bg-sky-50 p-3 text-sm">{ticket.ai_draft_reply}</p>
          </section>
        )}
        {ticket.final_reply && (
          <section>
            <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500">Финален отговор</h3>
            <p className="whitespace-pre-wrap rounded-xl bg-green-50 p-3 text-sm">{ticket.final_reply}</p>
          </section>
        )}
        <section className="rounded-xl border border-gray-200 p-3">
          <h3 className="mb-2 text-sm font-semibold">Смяна на статус</h3>
          <div className="flex gap-2">
            <select value={status} onChange={(e) => setStatus(e.target.value as Status)} className="min-h-11 min-w-0 flex-1 rounded-xl border border-gray-300 bg-white px-3">
              {options.map((s) => (
                <option key={s} value={s} disabled={!STAFF_SETTABLE_STATUSES.includes(s)}>{STATUS_BG[s]} ({s})</option>
              ))}
            </select>
            <Button variant="secondary" onClick={saveStatus} loading={busy === "status"} disabled={status === ticket.status}>Запази</Button>
          </div>
        </section>
        {!sent && ticket.status !== "Closed" && (
          <section className="rounded-xl border border-gray-200 p-3">
            <h3 className="mb-2 text-sm font-semibold">Редактирай и изпрати отговор</h3>
            <textarea value={reply} onChange={(e) => setReply(e.target.value)} rows={7} maxLength={3000} className="w-full rounded-xl border border-gray-300 p-3 text-sm" />
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="text-xs text-gray-400">{reply.length}/3000</span>
              <Button onClick={send} loading={busy === "send"} disabled={reply.trim().length < 10}>Изпрати на клиента</Button>
            </div>
          </section>
        )}
        {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
      </div>
    </div>
  );
}
