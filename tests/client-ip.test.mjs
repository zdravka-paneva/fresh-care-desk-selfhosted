import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Behaviour check of clientIp without the "server-only" import: evaluate the function source.
const src = readFileSync(new URL("../lib/server/rate-limit.ts", import.meta.url), "utf8");
const body = src.slice(src.indexOf("export function clientIp"), src.indexOf("export function rateLimited"))
  .replace("export function clientIp(req: Request)", "function clientIp(req)");
const clientIp = new Function(`${body}; return clientIp;`)();
const req = (h) => ({ headers: new Headers(h) });

test("spoofed first X-Forwarded-For entry is ignored", () => {
  assert.equal(clientIp(req({ "x-forwarded-for": "1.1.1.1, 203.0.113.9" })), "203.0.113.9");
  assert.equal(clientIp(req({ "x-real-ip": "203.0.113.9", "x-forwarded-for": "6.6.6.6, 203.0.113.9" })), "203.0.113.9");
  assert.equal(clientIp(req({})), "unknown");
});
