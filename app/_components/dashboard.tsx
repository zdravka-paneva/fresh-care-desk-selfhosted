"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { CLOSED_STATUSES, DEPARTMENTS, DEPARTMENT_BG, STATUSES, STATUS_BG, URGENCIES, type Ticket } from "@/lib/shared";
import { fmtDateTime } from "@/lib/client/format";
import { Alert, Brand, Button } from "./ui";
import { DeptLabel, StatusBadge, UrgencyBadge } from "./badges";
import TicketDetail from "./ticket-detail";
import AssistantChat from "./assistant-chat";

type Staff = { email: string; full_name: string; role: "agent" | "manager" } | null;
type LogRow = Record<string, string | number | null>;
type Tab = "tickets" | "security" | "errors" | "assistant";

const POLL_MS = 5000;

export default function Dashboard({ staff, onSignOut }: { staff: NonNullable<Staff>; onSignOut: () => void }) {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [live, setLive] = useState<"connecting" | "live" | "offline">("connecting");
  const [selected, setSelected] = useState<string | null>(null);
  const [fStatus, setFStatus] = useState("");
  const [fDept, setFDept] = useState("");
  const [fUrg, setFUrg] = useState("");
  const [onlyOpen, setOnlyOpen] = useState(false);
  const [tab, setTab] = useState<Tab>("tickets");

  const fetchTickets = useCallback(async (): Promise<{ data: Ticket[] | null; error: boolean }> => {
    try {
      const res = await fetch("/api/staff/tickets", { cache: "no-store" });
      if (res.status === 401) { onSignOut(); return { data: null, error: true }; }
      const j = (await res.json()) as { ok: boolean; tickets?: Ticket[] };
      return j.ok ? { data: j.tickets ?? [], error: false } : { data: null, error: true };
    } catch {
      return { data: null, error: true };
    }
  }, [onSignOut]);
  const applyResult = useCallback((data: Ticket[] | null, err: boolean) => {
    setLoading(false);
    setLive(err ? "offline" : "live");
    if (err) setError("Запитванията не можаха да се заредят. Опитайте „Обнови“.");
    else { setError(null); setTickets(data ?? []); }
  }, []);
  const load = () => { setLoading(true); fetchTickets().then(({ data, error }) => applyResult(data, error)); };

  // "Live" = polling every 5 s (self-hosted replacement of Supabase Realtime); paused while the tab is hidden.
  useEffect(() => {
    let alive = true;
    const tick = () => { if (!document.hidden) fetchTickets().then(({ data, error }) => { if (alive) applyResult(data, error); }); };
    tick();
    const id = setInterval(tick, POLL_MS);
    return () => { alive = false; clearInterval(id); };
  }, [fetchTickets, applyResult]);

  const [logsFor, setLogsFor] = useState<{ tab: Tab; rows: LogRow[]; failed: boolean } | null>(null);
  useEffect(() => {
    if (tab !== "security" && tab !== "errors") return;
    let alive = true;
    fetch(`/api/staff/logs?type=${tab}`, { cache: "no-store" })
      .then((r) => r.json() as Promise<{ ok: boolean; rows?: LogRow[] }>)
      .then((j) => { if (alive) setLogsFor({ tab, rows: j.rows ?? [], failed: !j.ok }); })
      .catch(() => { if (alive) setLogsFor({ tab, rows: [], failed: true }); });
    return () => { alive = false; };
  }, [tab]);
  // Only rows that belong to the open tab (never the other table's rows under these headers)
  const logs = logsFor && logsFor.tab === tab ? logsFor.rows : [];
  const logsFailed = !!logsFor && logsFor.tab === tab && logsFor.failed;

  const open = useMemo(() => tickets.filter((t) => !CLOSED_STATUSES.includes(t.status)), [tickets]);
  const stats = useMemo(() => ({
    byDept: DEPARTMENTS.map((d) => [d, open.filter((t) => t.department === d).length] as const),
    byUrg: URGENCIES.map((u) => [u, open.filter((t) => t.urgency === u).length] as const),
  }), [open]);
  const filtered = useMemo(() => tickets.filter((t) =>
    (!fStatus || t.status === fStatus) && (!fDept || t.department === fDept) && (!fUrg || t.urgency === fUrg) && (!onlyOpen || !CLOSED_STATUSES.includes(t.status)),
  ), [tickets, fStatus, fDept, fUrg, onlyOpen]);
  const current = tickets.find((t) => t.id === selected) ?? null;
  const selectCls = "min-h-10 rounded-xl border border-gray-300 bg-white px-3 text-sm";

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-3 py-4 sm:px-6">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <Brand subtitle="Fresh Care Desk · табло" />
        <div className="flex items-center gap-3 text-sm">
          <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${live === "live" ? "bg-green-50 text-green-700" : live === "offline" ? "bg-red-50 text-red-700" : "bg-gray-100 text-gray-600"}`}>
            <span className={`h-2 w-2 rounded-full ${live === "live" ? "bg-green-500 animate-pulse" : live === "offline" ? "bg-red-500" : "bg-gray-400"}`} />
            {live === "live" ? "На живо" : live === "offline" ? "Няма връзка" : "Свързване…"}
          </span>
          <span className="hidden text-gray-600 sm:inline">{staff.full_name}{staff.role === "manager" ? " · мениджър" : ""}</span>
          <Button variant="secondary" className="min-h-9 px-3 py-1.5 text-sm" onClick={onSignOut}>Изход</Button>
        </div>
      </header>


      <section className="mb-4 grid gap-3 lg:grid-cols-3">
        <div className="rounded-2xl border border-gray-200 bg-white p-4">
          <div className="text-sm text-gray-500">Отворени запитвания</div>
          <div className="mt-1 text-3xl font-bold">{open.length}</div>
          <div className="mt-1 text-xs text-gray-500">без Автоматичен отговор, Одобрено и изпратено, Отказано, Затворено</div>
        </div>
        <div className="rounded-2xl border border-gray-200 bg-white p-4">
          <div className="mb-2 text-sm text-gray-500">Отворени по отдел</div>
          <ul className="space-y-1 text-sm">
            {stats.byDept.map(([d, n]) => (
              <li key={d}><button onClick={() => { setFDept(fDept === d ? "" : d); setOnlyOpen(true); }} className="flex w-full justify-between rounded px-1 hover:bg-gray-50"><span>{DEPARTMENT_BG[d]}</span><strong>{n}</strong></button></li>
            ))}
          </ul>
        </div>
        <div className="rounded-2xl border border-gray-200 bg-white p-4">
          <div className="mb-2 text-sm text-gray-500">Отворени по спешност</div>
          <div className="grid grid-cols-3 gap-2">
            {stats.byUrg.map(([u, n]) => (
              <button key={u} onClick={() => { setFUrg(fUrg === u ? "" : u); setOnlyOpen(true); }} className={`rounded-xl p-3 text-center ${u === "High" ? "bg-red-50 text-red-800 ring-1 ring-red-200" : u === "Medium" ? "bg-orange-50 text-orange-800" : "bg-gray-50 text-gray-700"}`}>
                <div className="text-2xl font-bold">{n}</div><div className="text-xs">{u === "High" ? "Спешни" : u === "Medium" ? "Средни" : "Ниски"}</div>
              </button>
            ))}
          </div>
        </div>
      </section>

      <nav className="mb-3 flex gap-1 overflow-x-auto">
        {([["tickets", "Запитвания"], ["security", "Сигурност"], ["errors", "Грешки"], ...(staff.role === "manager" ? [["assistant", "Асистент"]] : [])] as [Tab, string][]).map(([k, l]) => (
          <button key={k} onClick={() => setTab(k)} className={`whitespace-nowrap rounded-xl px-4 py-2 text-sm font-medium ${tab === k ? "bg-brand-600 text-white" : "text-gray-700 hover:bg-white"}`}>{l}</button>
        ))}
      </nav>

      {tab === "assistant" && staff.role === "manager" && <AssistantChat />}

      {(tab === "security" || tab === "errors") && logsFailed && <div className="mb-3"><Alert>Журналът не можа да се зареди. Опитайте отново.</Alert></div>}
      {(tab === "security" || tab === "errors") && (
        <div className="overflow-x-auto rounded-2xl border border-gray-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500">
              <tr>{tab === "security" ? ["Време", "Поле", "Детектор", "Score", "Причина", "Оригинален текст"].map((h) => <th key={h} className="px-3 py-2">{h}</th>) : ["Време", "Workflow", "Нод", "Код", "Съобщение", "Изпълнение"].map((h) => <th key={h} className="px-3 py-2">{h}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {logs.length === 0 && <tr><td colSpan={6} className="px-3 py-6 text-center text-gray-400">Няма записи.</td></tr>}
              {logs.map((r) => tab === "security" ? (
                <tr key={String(r.id)} className="align-top"><td className="px-3 py-2 whitespace-nowrap">{fmtDateTime(String(r.created_at))}</td><td className="px-3 py-2">{r.source_field}</td><td className="px-3 py-2">{r.detector}</td><td className="px-3 py-2">{r.score ?? "—"}</td><td className="px-3 py-2 max-w-xs">{r.detection_reason}</td><td className="px-3 py-2 max-w-md whitespace-pre-wrap text-gray-600">{r.original_text}</td></tr>
              ) : (
                <tr key={String(r.id)} className="align-top"><td className="px-3 py-2 whitespace-nowrap">{fmtDateTime(String(r.created_at))}</td><td className="px-3 py-2">{r.workflow_name}</td><td className="px-3 py-2">{r.node_name}</td><td className="px-3 py-2">{r.error_code}</td><td className="px-3 py-2 max-w-md">{r.error_message}</td><td className="px-3 py-2">{r.execution_url ? <a className="text-brand-700 underline" href={String(r.execution_url)} target="_blank" rel="noreferrer noopener">отвори</a> : r.execution_id}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "tickets" && (
        <>
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <select aria-label="Статус" value={fStatus} onChange={(e) => setFStatus(e.target.value)} className={selectCls}>
              <option value="">Всички статуси</option>{STATUSES.map((s) => <option key={s} value={s}>{STATUS_BG[s]}</option>)}
            </select>
            <select aria-label="Отдел" value={fDept} onChange={(e) => setFDept(e.target.value)} className={selectCls}>
              <option value="">Всички отдели</option>{DEPARTMENTS.map((d) => <option key={d} value={d}>{DEPARTMENT_BG[d]}</option>)}
            </select>
            <select aria-label="Спешност" value={fUrg} onChange={(e) => setFUrg(e.target.value)} className={selectCls}>
              <option value="">Всяка спешност</option>{URGENCIES.map((u) => <option key={u} value={u}>{u}</option>)}
            </select>
            <label className="flex items-center gap-2 px-2 text-sm"><input type="checkbox" checked={onlyOpen} onChange={(e) => setOnlyOpen(e.target.checked)} className="h-4 w-4" /> Само отворени</label>
            {(fStatus || fDept || fUrg || onlyOpen) && <button onClick={() => { setFStatus(""); setFDept(""); setFUrg(""); setOnlyOpen(false); }} className="text-sm text-gray-500 underline">Изчисти</button>}
            <span className="ml-auto text-sm text-gray-500">{filtered.length} от {tickets.length}</span>
            <Button variant="secondary" className="min-h-9 px-3 py-1.5 text-sm" onClick={load} loading={loading}>Обнови</Button>
          </div>
          {error && <div className="mb-3"><Alert>{error}</Alert></div>}
          <div className="grid gap-4 lg:grid-cols-5">
            <div className={`space-y-2 ${current ? "hidden lg:col-span-3 lg:block" : "lg:col-span-5"}`}>
              {!loading && filtered.length === 0 && <div className="rounded-2xl border border-dashed border-gray-300 bg-white p-8 text-center text-gray-500">Няма запитвания.</div>}
              {filtered.map((t) => (
                <button key={t.id} onClick={() => setSelected(t.id)}
                  className={`block w-full rounded-2xl border bg-white p-3 text-left shadow-sm transition hover:shadow ${t.urgency === "High" && !CLOSED_STATUSES.includes(t.status) ? "border-red-300 border-l-4 border-l-red-600 bg-red-50/40" : "border-gray-200"} ${selected === t.id ? "ring-2 ring-brand-500" : ""}`}>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold">{t.ticket_number}</span>
                    <StatusBadge status={t.status} />
                    <UrgencyBadge urgency={t.urgency} />
                    {t.injection_detected && <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-800">Injection</span>}
                    <span className="ml-auto text-xs text-gray-500">{fmtDateTime(t.created_at)}</span>
                  </div>
                  <div className="mt-1 text-sm text-gray-700"><span className="font-medium">{t.customer_name}</span> · {t.delivery_number} · <DeptLabel d={t.department} />{t.rule_applied ? ` · ${t.rule_applied}` : ""}</div>
                  <div className="mt-1 line-clamp-2 text-sm text-gray-600">{t.ai_summary ?? t.message}</div>
                </button>
              ))}
            </div>
            {current && (
              <aside className="lg:col-span-2">
                <div className="sticky top-4 flex max-h-[calc(100dvh-2rem)] flex-col overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-sm">
                  <TicketDetail key={current.id} ticket={current} onClose={() => setSelected(null)} onChanged={load} />
                </div>
              </aside>
            )}
          </div>
        </>
      )}
    </div>
  );
}
