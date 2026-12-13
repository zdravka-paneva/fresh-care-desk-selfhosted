import { connection } from "next/server";
import { db } from "@/lib/server/db";
import { errorResponse, okResponse } from "@/lib/server/n8n";
import { currentStaff } from "@/lib/server/staff-auth";

const COLS = `id, ticket_number, created_at, updated_at, delivery_number, customer_name, customer_email, message, photo_path,
  photo_description, language, department, sentiment, sentiment_strength, sentiment_confidence, urgency, ai_summary,
  ai_draft_reply, final_reply, compensation_requested, affected_recipes, compensation_eur::float8 as compensation_eur,
  answer_found_in_kb, injection_detected, days_since_delivery, box_amount_eur::float8 as box_amount_eur, rule_applied,
  status, status_reason, handled_by, approval_comment, reply_sent_at`;

/** Staff only: latest 300 tickets (the dashboard polls this every few seconds). */
export async function GET() {
  await connection();
  try {
    if (!(await currentStaff())) return errorResponse("UNAUTHORIZED");
    const { rows } = await db().query(`select ${COLS} from tickets order by created_at desc limit 300`);
    return okResponse({ tickets: rows });
  } catch (e) {
    console.error("[staff/tickets]", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
