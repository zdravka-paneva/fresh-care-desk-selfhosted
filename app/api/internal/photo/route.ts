import { timingSafeEqual } from "node:crypto";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { PHOTO_PATH_RE } from "@/lib/shared";

const MIME: Record<string, string> = { jpg: "image/jpeg", png: "image/png", webp: "image/webp" };
const notFound = () => new Response("Not found", { status: 404 });

function secretOk(given: string | null) {
  const expected = process.env.N8N_WEBHOOK_SECRET ?? "";
  if (!given || !expected) return false;
  const a = Buffer.from(given), b = Buffer.from(expected);
  return a.length === b.length && timingSafeEqual(a, b);
}

/**
 * Internal only: n8n (docker network `edge`, http://app:3000) reads a customer photo for the vision step.
 * Requires X-Webhook-Secret and refuses anything that came through the reverse proxy (NPM always sets
 * X-Real-IP / X-Forwarded-For), so the route is not usable from the internet even with the secret.
 */
export async function GET(req: Request) {
  if (req.headers.get("x-real-ip") || req.headers.get("x-forwarded-for")) return notFound();
  if (!secretOk(req.headers.get("x-webhook-secret"))) return notFound();
  const p = new URL(req.url).searchParams.get("path") ?? "";
  if (!PHOTO_PATH_RE.test(p)) return notFound();
  try {
    const buf = await readFile(/*turbopackIgnore: true*/ path.join(process.env.UPLOAD_DIR ?? "/data/uploads", p));
    return new Response(new Uint8Array(buf), {
      headers: { "Content-Type": MIME[p.split(".").pop()!], "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
    });
  } catch {
    return notFound();
  }
}
