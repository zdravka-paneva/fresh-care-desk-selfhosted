// Creates or updates a staff account in our own Postgres (self-hosted replacement of Supabase Auth users).
// Usage on the server (the password is read from the environment, never from the command line history):
//   docker compose exec -e STAFF_PASSWORD='...' app node scripts/create-staff.mjs agent@freshbox.example.com "Елена Димитрова (служител)" agent
// Uses the n8n data role because the app role (fcd_app) may not write to `staff`: set DATABASE_URL_ADMIN in the exec.
import { randomBytes, scryptSync } from "node:crypto";
import pg from "pg";

const [email, fullName, role = "agent"] = process.argv.slice(2);
const pw = process.env.STAFF_PASSWORD ?? "";
const url = process.env.DATABASE_URL_ADMIN;
if (!email || !fullName || !["agent", "manager"].includes(role)) {
  console.error('usage: node scripts/create-staff.mjs <email> "<full name>" <agent|manager>'); process.exit(1);
}
if (pw.length < 12) { console.error("STAFF_PASSWORD must be at least 12 characters"); process.exit(1); }
if (!url) { console.error("DATABASE_URL_ADMIN is not set"); process.exit(1); }

const N = 16384, R = 8, P = 1;
const salt = randomBytes(16);
const hash = scryptSync(pw, salt, 64, { N, r: R, p: P, maxmem: 64 * 1024 * 1024 });
const stored = `scrypt$${N}$${R}$${P}$${salt.toString("base64")}$${hash.toString("base64")}`;

const client = new pg.Client({ connectionString: url });
await client.connect();
const { rows } = await client.query(
  `insert into staff (email, full_name, role, password_hash) values (lower($1), $2, $3, $4)
   on conflict (email) do update set full_name = excluded.full_name, role = excluded.role, password_hash = excluded.password_hash, active = true
   returning id`,
  [email, fullName, role, stored],
);
// New password or role: log out every existing session of this account.
await client.query("delete from staff_sessions where staff_id = $1", [rows[0].id]);
await client.end();
console.log(`staff account ready: ${email.toLowerCase()} (${role})`);
