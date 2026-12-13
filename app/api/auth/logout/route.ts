import { errorResponse, okResponse } from "@/lib/server/n8n";
import { destroySession, sameOrigin } from "@/lib/server/staff-auth";

export async function POST(req: Request) {
  if (!sameOrigin(req)) return errorResponse("FORBIDDEN");
  try { await destroySession(); } catch { /* cookie is removed anyway */ }
  return okResponse({});
}
