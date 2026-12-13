import "server-only";
import { Pool } from "pg";

// One pool per server process. DATABASE_URL uses the least-privilege role fcd_app (see deploy/db/init/sql/schema.sql).
const g = globalThis as unknown as { __fcdPool?: Pool };

export function db(): Pool {
  if (!g.__fcdPool) {
    const url = process.env.DATABASE_URL;
    if (!url) throw new Error("CONFIG");
    g.__fcdPool = new Pool({ connectionString: url, max: 10, statement_timeout: 10_000 });
  }
  return g.__fcdPool;
}
