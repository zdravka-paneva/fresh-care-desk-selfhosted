import { readFile } from "node:fs/promises";
import path from "node:path";
import { errorResponse } from "@/lib/server/n8n";
import { currentStaff } from "@/lib/server/staff-auth";
import { PHOTO_PATH_RE } from "@/lib/shared";

const MIME: Record<string, string> = { jpg: "image/jpeg", png: "image/png", webp: "image/webp" };

/** Staff only: serves a customer photo from the server's upload volume (strict path pattern, no traversal). */
export async function GET(req: Request) {
  try {
    if (!(await currentStaff())) return errorResponse("UNAUTHORIZED");
    const p = new URL(req.url).searchParams.get("path") ?? "";
    if (!PHOTO_PATH_RE.test(p)) return errorResponse("VALIDATION");
    const dir = process.env.UPLOAD_DIR ?? "/data/uploads";
    const buf = await readFile(/*turbopackIgnore: true*/ path.join(dir, p));
    return new Response(new Uint8Array(buf), {
      headers: { "Content-Type": MIME[p.split(".").pop()!], "Cache-Control": "private, max-age=300", "X-Content-Type-Options": "nosniff" },
    });
  } catch {
    return errorResponse("NOT_FOUND");
  }
}
