export const fmtDateTime = (iso: string | null | undefined) =>
  iso
    ? new Intl.DateTimeFormat("bg-BG", { timeZone: "Europe/Sofia", dateStyle: "short", timeStyle: "short" }).format(new Date(iso))
    : "—";

export const fmtEur = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === "" ? "—" : `€${Number(v).toFixed(2)}`;

export async function postJson<T>(url: string, body: unknown): Promise<{ status: number; data: T }> {
  let res: Response;
  try {
    res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    // Network error (offline, connection cut): never leave the UI spinning
    return { status: 0, data: { ok: false, code: "NETWORK", message: "Няма връзка със сървъра. Проверете интернета и опитайте отново." } as T };
  }
  let data: unknown = null;
  try {
    data = await res.json();
  } catch {
    data = { ok: false, code: "INTERNAL", message: "Сървърът не отговори. Опитайте отново." };
  }
  return { status: res.status, data: data as T };
}

export type ApiError = { ok: false; code: string; message: string };
