"use client";

import { useRef, useState } from "react";
import { postJson, type ApiError } from "@/lib/client/format";
import { Button, inputCls } from "./ui";

type Msg = { role: "user" | "assistant"; text: string; blocked?: boolean };
const EXAMPLES = ["Колко компенсации дадохме тази седмица и за каква обща сума?", "Покажи всички High запитвания, които още са отворени", "Колко рекламации има по вид кутия днес?"];

export default function AssistantChat() {
  const [sessionId, setSessionId] = useState(() => crypto.randomUUID());
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  async function ask(q: string) {
    const question = q.trim();
    if (!question || busy) return;
    setMsgs((m) => [...m, { role: "user", text: question }]);
    setText(""); setBusy(true);
    const { data } = await postJson<{ ok: true; reply: string; blocked: boolean } | ApiError>(
      "/api/staff/assistant", { session_id: sessionId, message: question });
    setBusy(false);
    setMsgs((m) => [...m, data.ok ? { role: "assistant", text: data.reply, blocked: data.blocked } : { role: "assistant", text: data.message, blocked: true }]);
    setTimeout(() => end.current?.scrollIntoView({ behavior: "smooth" }), 50);
  }

  return (
    <div className="flex h-[70vh] flex-col rounded-2xl border border-gray-200 bg-white">
      <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
        <div><div className="font-semibold">Асистент за мениджъра</div><div className="text-xs text-gray-500">Само четене · отговаря от базата със запитвания</div></div>
        <button onClick={() => { setSessionId(crypto.randomUUID()); setMsgs([]); }} className="rounded-lg px-3 py-2 text-sm text-brand-700 hover:bg-brand-50">Нов разговор</button>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {msgs.length === 0 && (
          <div className="space-y-2">
            <p className="text-sm text-gray-500">Примерни въпроси:</p>
            {EXAMPLES.map((e) => <button key={e} onClick={() => ask(e)} className="block w-full rounded-xl border border-gray-200 px-3 py-2 text-left text-sm hover:bg-gray-50">{e}</button>)}
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm ${m.role === "user" ? "bg-brand-600 text-white" : m.blocked ? "bg-amber-50 text-amber-900" : "bg-gray-100 text-gray-900"}`}>{m.text}</div>
          </div>
        ))}
        {busy && <div className="text-sm text-gray-400">Асистентът мисли…</div>}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); ask(text); }} className="flex gap-2 border-t border-gray-200 p-3">
        <input value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} className={inputCls} placeholder="Попитайте за запитванията…" />
        <Button type="submit" loading={busy} disabled={!text.trim()}>Питай</Button>
      </form>
    </div>
  );
}
