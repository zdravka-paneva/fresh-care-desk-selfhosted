import { callN8n, errorResponse, isTimeout, mapN8nError, okResponse } from "@/lib/server/n8n";
import { clientIp, rateLimited } from "@/lib/server/rate-limit";
import { assistantInput, assistantResult, readJson } from "@/lib/server/schemas";
import { getStaff } from "@/lib/server/staff-auth";

export const maxDuration = 60;

/** Manager only: analytics assistant (n8n WF-6 re-checks role = manager on every message). */
export async function POST(req: Request) {
  let staff;
  try {
    staff = await getStaff(req, { write: true });
  } catch {
    return errorResponse("INTERNAL");
  }
  if (staff === "unauthenticated") return errorResponse("UNAUTHORIZED");
  if (staff === "forbidden" || staff.role !== "manager") return errorResponse("FORBIDDEN", "Асистентът е достъпен само за мениджъри.");
  if (rateLimited(`assistant:${staff.userId}:${clientIp(req)}`, 20)) return errorResponse("RATE_LIMITED");
  let body: unknown;
  try {
    body = await readJson(req, 8192);
  } catch {
    return errorResponse("VALIDATION");
  }
  const parsed = assistantInput.safeParse(body);
  if (!parsed.success) return errorResponse("VALIDATION");
  try {
    const r = await callN8n("fcd-assistant", { ...parsed.data, staff_user_id: staff.userId });
    if (r.status !== 200) return mapN8nError(r);
    const out = assistantResult.safeParse(r.data);
    if (!out.success) return errorResponse("INTERNAL");
    return okResponse({ reply: out.data.reply, blocked: out.data.blocked });
  } catch (e) {
    if (isTimeout(e)) return errorResponse("TIMEOUT");
    console.error("[staff/assistant] n8n call failed:", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
