import "server-only";

/**
 * In-memory rate limit per IP (single app container). Protects the AI budget and the login from abuse.
 */
const buckets = new Map<string, { count: number; reset: number }>();

/**
 * The app is reachable only through NGINX Proxy Manager, which sets X-Real-IP = $remote_addr and APPENDS
 * $remote_addr to X-Forwarded-For. The first X-Forwarded-For entry is client-controlled (spoofable), so we
 * use X-Real-IP, else the LAST X-Forwarded-For entry (the one the proxy added).
 */
export function clientIp(req: Request) {
  const real = req.headers.get("x-real-ip")?.trim();
  if (real) return real;
  const parts = (req.headers.get("x-forwarded-for") ?? "").split(",").map((p) => p.trim()).filter(Boolean);
  return parts.at(-1) ?? "unknown";
}

export function rateLimited(key: string, limit: number, windowMs = 60_000) {
  const now = Date.now();
  if (buckets.size > 5000) {
    for (const [k, v] of buckets) if (v.reset < now) buckets.delete(k);
  }
  const b = buckets.get(key);
  if (!b || b.reset < now) {
    buckets.set(key, { count: 1, reset: now + windowMs });
    return false;
  }
  b.count += 1;
  return b.count > limit;
}
