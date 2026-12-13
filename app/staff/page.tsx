"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { postJson, type ApiError } from "@/lib/client/format";
import { Alert, Brand, Button, Card, Field, inputCls } from "../_components/ui";
import Dashboard from "../_components/dashboard";

type Staff = { email: string; full_name: string; role: "agent" | "manager" };

export default function StaffPage() {
  const [staff, setStaff] = useState<Staff | null>(null);
  const [ready, setReady] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMe = useCallback(async () => {
    try {
      const res = await fetch("/api/staff/me", { cache: "no-store" });
      const j = (await res.json()) as { ok: boolean; staff?: Staff };
      setStaff(j.ok && j.staff ? j.staff : null);
    } catch {
      setStaff(null);
    }
    setReady(true);
  }, []);

  // eslint-disable-next-line react-hooks/set-state-in-effect -- one-off session check on mount
  useEffect(() => { loadMe(); }, [loadMe]);

  async function login(e: React.FormEvent) {
    e.preventDefault();
    setError(null); setBusy(true);
    const { data } = await postJson<{ ok: true } | ApiError>("/api/auth/login", { email: email.trim(), password });
    setBusy(false);
    if (!data.ok) { setError(data.code === "UNAUTHORIZED" ? "Грешен имейл или парола." : data.message); return; }
    setPassword("");
    await loadMe();
  }

  const signOut = useCallback(async () => {
    await postJson("/api/auth/logout", {});
    setStaff(null);
  }, []);

  if (!ready) return <div className="grid flex-1 place-items-center text-gray-400">Зареждане…</div>;
  if (staff) return <Dashboard staff={staff} onSignOut={signOut} />;

  return (
    <main className="mx-auto w-full max-w-md flex-1 px-4 py-10">
      <div className="mb-6"><Brand subtitle="Вход за служители" /></div>
      <Card>
        <form onSubmit={login} className="space-y-4">
          <Field label="Служебен имейл" htmlFor="email"><input id="email" type="email" autoComplete="username" className={inputCls} value={email} onChange={(e) => setEmail(e.target.value)} required /></Field>
          <Field label="Парола" htmlFor="password"><input id="password" type="password" autoComplete="current-password" className={inputCls} value={password} onChange={(e) => setPassword(e.target.value)} required /></Field>
          {error && <Alert>{error}</Alert>}
          <Button type="submit" loading={busy} className="w-full">Вход</Button>
        </form>
      </Card>
      <p className="mt-6 text-center text-sm text-gray-500"><Link href="/" className="hover:underline">← Към формата за клиенти</Link></p>
    </main>
  );
}
