// Applies pending SQL migrations from ../supabase/migrations before each build.
// Uses the Postgres URL that the Vercel–Supabase integration provides. It never fails the
// build: if no database URL is set or a migration errors, the site still deploys and the
// pipeline keeps writing the columns that exist.
import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const url = process.env.SUPABASE_DB_URL || process.env.POSTGRES_URL_NON_POOLING || process.env.POSTGRES_URL;
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../supabase/migrations");

async function main() {
  if (!url) return console.log("migrate: no database URL configured; skipping");
  let files;
  try {
    files = (await readdir(dir)).filter((f) => f.endsWith(".sql")).sort();
  } catch {
    return console.log("migrate: migrations folder not available in this build; skipping");
  }
  const { default: pg } = await import("pg");
  // Supabase's pooler presents a certificate Node doesn't chain by default; the connection is still encrypted.
  const client = new pg.Client({ connectionString: url.replace(/[?&]sslmode=[^&]*/, ""), ssl: { rejectUnauthorized: false } });
  await client.connect();
  try {
    await client.query("create table if not exists public.schema_migrations (version text primary key, applied_at timestamptz not null default now())");
    await client.query("alter table public.schema_migrations enable row level security");
    const { rows: base } = await client.query("select to_regclass('public.stories') is not null as exists");
    if (base[0].exists) await client.query("insert into public.schema_migrations(version) values ('001_initial.sql') on conflict do nothing");
    const { rows } = await client.query("select version from public.schema_migrations");
    const done = new Set(rows.map((r) => r.version));
    for (const file of files) {
      if (done.has(file)) continue;
      console.log("migrate: applying", file);
      await client.query(await readFile(path.join(dir, file), "utf8"));
      await client.query("insert into public.schema_migrations(version) values ($1) on conflict do nothing", [file]);
    }
    console.log("migrate: up to date");
  } finally {
    await client.end();
  }
}

main().catch((err) => console.log("migrate: skipped after error:", err.message));
