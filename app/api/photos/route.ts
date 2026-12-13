import { randomUUID } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { errorResponse, okResponse } from "@/lib/server/n8n";
import { clientIp, rateLimited } from "@/lib/server/rate-limit";
import { sameOrigin } from "@/lib/server/staff-auth";
import { MAX_PHOTO_BYTES } from "@/lib/shared";

/** Real type by magic bytes (never by file name or Content-Type). */
function sniff(b: Uint8Array): "jpg" | "png" | "webp" | null {
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "jpg";
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return "png";
  const s = (a: number, z: number) => String.fromCharCode(...b.slice(a, z));
  if (s(0, 4) === "RIFF" && s(8, 12) === "WEBP") return "webp";
  return null;
}

/** Public: customer photo upload -> server volume (replaces the private Supabase bucket). Returns only the path. */
export async function POST(req: Request) {
  if (!sameOrigin(req)) return errorResponse("FORBIDDEN");
  if (rateLimited(`photo:${clientIp(req)}`, 10)) return errorResponse("RATE_LIMITED");
  const len = Number(req.headers.get("content-length") ?? 0);
  if (len > MAX_PHOTO_BYTES + 64 * 1024) return errorResponse("VALIDATION", "Снимката е над 5 MB.");
  try {
    const form = await req.formData();
    const file = form.get("photo");
    if (!(file instanceof Blob) || file.size === 0 || file.size > MAX_PHOTO_BYTES) {
      return errorResponse("VALIDATION", "Снимката е над 5 MB или липсва.");
    }
    const buf = new Uint8Array(await file.arrayBuffer());
    const ext = sniff(buf);
    if (!ext) return errorResponse("VALIDATION", "Позволени са само снимки JPG, JPEG, PNG или WEBP.");
    const rel = `incoming/${randomUUID()}.${ext}`;
    const dir = process.env.UPLOAD_DIR ?? "/data/uploads";
    await mkdir(/*turbopackIgnore: true*/ path.join(dir, "incoming"), { recursive: true });
    await writeFile(/*turbopackIgnore: true*/ path.join(dir, rel), buf, { flag: "wx", mode: 0o640 });
    return okResponse({ path: rel });
  } catch (e) {
    console.error("[photos]", e instanceof Error ? e.message : "unknown");
    return errorResponse("INTERNAL");
  }
}
