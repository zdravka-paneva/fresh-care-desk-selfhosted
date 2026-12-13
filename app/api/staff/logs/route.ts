import { connection } from "next/server";
import { db } from "@/lib/server/db";
import { errorResponse, okResponse } from "@/lib/server/n8n";
import { currentStaff } from "@/lib/server/staff-auth";

/** Staff only: last 50 rows of security_log or error_log (fixed table names, never from the request). */
export async function GET(req: Request) {
  await connection();
  try {
    if (!(await currentStaff())) return errorResponse("UNAUTHORIZED");
    const type = new URL(req.url).searchParams.get("type");
    const table = type === "security" ? "security_log" : type === "errors" ? "error_log" : null;
    if (!table) return errorResponse("VALIDATION");
    const { rows } = await db().query(`select * from ${table} order by created_at desc limit 50`);
    return okResponse({ rows });
  } catch (e) {
    console.error("[staff/logs]", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
