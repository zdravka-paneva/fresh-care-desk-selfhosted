import { z } from "zod";
import { db } from "@/lib/server/db";
import { errorResponse, okResponse } from "@/lib/server/n8n";
import { verifyPassword } from "@/lib/server/password";
import { clientIp, rateLimited } from "@/lib/server/rate-limit";
import { readJson } from "@/lib/server/schemas";
import { createSession, sameOrigin } from "@/lib/server/staff-auth";

const loginInput = z.object({ email: z.string().trim().toLowerCase().max(254), password: z.string().min(1).max(200) }).strict();
// Dummy hash so a wrong e-mail costs the same time as a wrong password (no user enumeration by timing).
const DUMMY = "scrypt$16384$8$1$AAAAAAAAAAAAAAAAAAAAAA==$" + Buffer.alloc(64).toString("base64");

/** Staff login (accounts live in our own Postgres table `staff`, passwords as scrypt hashes). */
export async function POST(req: Request) {
  if (!sameOrigin(req)) return errorResponse("FORBIDDEN");
  const ip = clientIp(req);
  if (rateLimited(`login:${ip}`, 10)) return errorResponse("RATE_LIMITED");
  let body: unknown;
  try { body = await readJson(req, 2048); } catch { return errorResponse("VALIDATION"); }
  const parsed = loginInput.safeParse(body);
  if (!parsed.success) return errorResponse("VALIDATION");
  try {
    const { rows } = await db().query("select id, password_hash, active from staff where email = $1", [parsed.data.email]);
    const s = rows[0];
    const ok = await verifyPassword(parsed.data.password, s?.password_hash ?? DUMMY);
    if (!s || !ok || !s.active) return errorResponse("UNAUTHORIZED", "Грешен имейл или парола.");
    await createSession(s.id);
    return okResponse({});
  } catch (e) {
    console.error("[auth/login]", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
