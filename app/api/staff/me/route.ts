import { connection } from "next/server";
import { errorResponse, okResponse } from "@/lib/server/n8n";
import { currentStaff } from "@/lib/server/staff-auth";

export async function GET() {
  await connection();
  try {
    const s = await currentStaff();
    if (!s) return errorResponse("UNAUTHORIZED");
    return okResponse({ staff: { email: s.email, full_name: s.fullName, role: s.role } });
  } catch {
    return errorResponse("INTERNAL");
  }
}
