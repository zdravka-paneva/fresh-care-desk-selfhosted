import "server-only";
import { createHash, randomBytes } from "node:crypto";
import { cookies } from "next/headers";
import { db } from "./db";

export type StaffIdentity = { userId: string; email: string; fullName: string; role: "agent" | "manager" };

export const SESSION_COOKIE = "fcd_session";
const SESSION_HOURS = 12;
const sha256 = (s: string) => createHash("sha256").update(s).digest("hex");

/** Creates a server-side session (only the SHA-256 of the token is stored) and sets an httpOnly cookie. */
export async function createSession(staffId: string) {
  const token = randomBytes(32).toString("base64url");
  const expires = new Date(Date.now() + SESSION_HOURS * 3600_000);
  await db().query("delete from staff_sessions where expires_at < now()");
  await db().query("insert into staff_sessions (token_hash, staff_id, expires_at) values ($1, $2, $3)", [sha256(token), staffId, expires]);
  (await cookies()).set(SESSION_COOKIE, token, {
    httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/", expires,
  });
}

export async function destroySession() {
  const jar = await cookies();
  const token = jar.get(SESSION_COOKIE)?.value;
  if (token) await db().query("delete from staff_sessions where token_hash = $1", [sha256(token)]);
  jar.delete(SESSION_COOKIE);
}

/** Current active staff member from the session cookie, re-checked against `staff` on every request. */
export async function currentStaff(): Promise<StaffIdentity | null> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token || token.length > 200) return null;
  const { rows } = await db().query(
    `select s.id, s.email, s.full_name, s.role from staff_sessions x join staff s on s.id = x.staff_id
     where x.token_hash = $1 and x.expires_at > now() and s.active`,
    [sha256(token)],
  );
  const s = rows[0];
  return s ? { userId: s.id, email: s.email, fullName: s.full_name, role: s.role } : null;
}

/** CSRF defence for state-changing requests (in addition to SameSite=strict): the Origin must be our own. */
export function sameOrigin(req: Request): boolean {
  const origin = req.headers.get("origin");
  if (!origin) return false;
  const expected = process.env.APP_ORIGIN;
  if (expected) return origin === expected;
  const host = req.headers.get("x-forwarded-host") ?? req.headers.get("host");
  try { return new URL(origin).host === host; } catch { return false; }
}

/** For API routes: returns the staff member or an error code. */
export async function getStaff(req: Request, opts: { write?: boolean } = {}): Promise<StaffIdentity | "unauthenticated" | "forbidden"> {
  if (opts.write && !sameOrigin(req)) return "forbidden";
  const s = await currentStaff();
  return s ?? "unauthenticated";
}
