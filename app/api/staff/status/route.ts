import { z } from "zod";
import { db } from "@/lib/server/db";
import { errorResponse, okResponse } from "@/lib/server/n8n";
import { readJson } from "@/lib/server/schemas";
import { getStaff } from "@/lib/server/staff-auth";
import { STAFF_SETTABLE_STATUSES } from "@/lib/shared";

const statusInput = z.object({
  ticket_id: z.uuid(),
  status: z.enum(STAFF_SETTABLE_STATUSES as [string, ...string[]]),
}).strict();

/** Staff: change a ticket's status (never to statuses that mean "an e-mail was sent"; the DB trigger enforces it too). */
export async function POST(req: Request) {
  let staff;
  try { staff = await getStaff(req, { write: true }); } catch { return errorResponse("INTERNAL"); }
  if (staff === "unauthenticated") return errorResponse("UNAUTHORIZED");
  if (staff === "forbidden") return errorResponse("FORBIDDEN");
  let body: unknown;
  try { body = await readJson(req, 1024); } catch { return errorResponse("VALIDATION"); }
  const parsed = statusInput.safeParse(body);
  if (!parsed.success) return errorResponse("VALIDATION");
  try {
    const r = await db().query("update tickets set status = $1, handled_by = $2 where id = $3",
      [parsed.data.status, staff.email, parsed.data.ticket_id]);
    if (r.rowCount === 0) return errorResponse("NOT_FOUND");
    return okResponse({ status: parsed.data.status });
  } catch (e) {
    console.error("[staff/status]", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
