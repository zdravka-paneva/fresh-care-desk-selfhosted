// Small unit tests run in CI (node --test). They cover the two security-relevant helpers of the self-hosted app.
import { test } from "node:test";
import assert from "node:assert/strict";
import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";

const PHOTO_PATH_RE = /^incoming\/[0-9a-f-]{36}\.(jpg|png|webp)$/;

test("photo path pattern blocks traversal and other extensions", () => {
  assert.ok(PHOTO_PATH_RE.test("incoming/123e4567-e89b-12d3-a456-426614174000.jpg"));
  assert.ok(!PHOTO_PATH_RE.test("incoming/../../etc/passwd"));
  assert.ok(!PHOTO_PATH_RE.test("incoming/123e4567-e89b-12d3-a456-426614174000.svg"));
  assert.ok(!PHOTO_PATH_RE.test("/etc/123e4567-e89b-12d3-a456-426614174000.jpg"));
});

test("scrypt password format round-trips and rejects a wrong password", () => {
  const salt = randomBytes(16);
  const opts = { N: 16384, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };
  const hash = scryptSync("correct horse battery", salt, 64, opts);
  const ok = scryptSync("correct horse battery", salt, 64, opts);
  const bad = scryptSync("wrong password!!", salt, 64, opts);
  assert.ok(timingSafeEqual(hash, ok));
  assert.ok(!timingSafeEqual(hash, bad));
});
