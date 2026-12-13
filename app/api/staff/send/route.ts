import { callN8n, errorResponse, isTimeout, mapN8nError, okResponse } from "@/lib/server/n8n";
import { readJson, sendInput } from "@/lib/server/schemas";
import { getStaff } from "@/lib/server/staff-auth";

export const maxDuration = 60;

/** Staff: send an edited reply to the customer (n8n WF-5 re-checks the staff member). */
export async function POST(req: Request) {
  let staff;
  try {
    staff = await getStaff(req, { write: true });
  } catch {
    return errorResponse("INTERNAL");
  }
  if (staff === "unauthenticated") return errorResponse("UNAUTHORIZED");
  if (staff === "forbidden") return errorResponse("FORBIDDEN");
  let body: unknown;
  try {
    body = await readJson(req, 16_384);
  } catch {
    return errorResponse("VALIDATION");
  }
  const parsed = sendInput.safeParse(body);
  if (!parsed.success) return errorResponse("VALIDATION", "Отговорът трябва да е между 10 и 3000 знака.");
  try {
    const r = await callN8n("fcd-send", { ...parsed.data, staff_user_id: staff.userId });
    if (r.status !== 200) return mapN8nError(r);
    return okResponse({ status: "Approved & sent" });
  } catch (e) {
    if (isTimeout(e)) return errorResponse("TIMEOUT");
    console.error("[staff/send] n8n call failed:", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
