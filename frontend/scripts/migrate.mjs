// Applies pending SQL migrations from ../supabase/migrations before each build.
// Uses the Postgres URL that the Vercel–Supabase integration provides. It never fails the
// build: if no database URL is set or a migration errors, the site still deploys and the
// pipeline keeps writing the columns that exist.
import { readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const url = process.env.SUPABASE_DB_URL || process.env.POSTGRES_URL_NON_POOLING || process.env.POSTGRES_URL;
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../supabase/migrations");

// The outcome is baked into the build so /api/health can report it (no URLs or secrets).
const statusFile = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../lib/migrate-status.json");
const report = (status, detail = "") =>
  writeFile(statusFile, JSON.stringify({ status, detail: String(detail).replace(/postgres(ql)?:\/\/\S+/g, "[url]").slice(0, 300), at: new Date().toISOString() }))
    .catch(() => {});

/** Split a Postgres URL by hand, so a password with unescaped @ # / ? : still works. */
export function parse(raw) {
  const m = raw.trim().match(/^postgres(?:ql)?:\/\/([^:]+):(.*)@([^@/:?#]+)(?::(\d+))?(?:\/([^?#]*))?(?:[?#].*)?$/s);
  if (!m) return { connectionString: raw.trim() };
  let password = m[2];
  try {
    password = decodeURIComponent(password);
  } catch {}
  let user = decodeURIComponent(m[1]);
  // The shared pooler needs "postgres.<project-ref>"; a direct-connection user name fails there.
  const ref = (process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL || "").match(/^https:\/\/([a-z0-9]+)\.supabase\.co/)?.[1];
  if (m[3].includes("pooler.supabase.com") && !user.includes(".") && ref) user = `${user}.${ref}`;
  return { user, password, host: m[3], port: Number(m[4] || 5432), database: m[5] || "postgres" };
}

async function main() {
  if (!url) {
    await report("no database URL");
    return console.log("migrate: no database URL configured; skipping");
  }
  let files;
  try {
    files = (await readdir(dir)).filter((f) => f.endsWith(".sql")).sort();
  } catch {
    await report("migrations folder not in build", dir);
    return console.log("migrate: migrations folder not available in this build; skipping");
  }
  const { default: pg } = await import("pg");
  // Supabase's pooler presents a certificate Node doesn't chain by default; the connection is still encrypted.
  const cfg = parse(url);
  // Supabase's template wraps the password in [brackets]; people often keep them.
  const passwords = [cfg.password];
  if (/^\[.*\]$/s.test(cfg.password || "")) passwords.unshift(cfg.password.slice(1, -1));
  let client;
  for (const [i, password] of passwords.entries()) {
    client = new pg.Client({ ...cfg, password, ssl: { rejectUnauthorized: false } });
    try {
      await client.connect();
      break;
    } catch (err) {
      if (i === passwords.length - 1) throw err;
    }
  }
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
    await report("up to date", files.join(", "));
  } finally {
    await client.end();
  }
}

if (process.argv[1] && process.argv[1].endsWith("migrate.mjs")) main().catch(async (err) => {
  console.log("migrate: skipped after error:", err.message);
  const p = url ? parse(url) : {};
  const ref = Boolean((process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL || "").match(/^https:\/\/([a-z0-9]+)\.supabase\.co/));
  await report("error", `${err.code || ""} ${err.message} (host ${p.host || "unparsed"}, user ${p.user ? p.user.split(".")[0] + (p.user.includes(".") ? ".<ref>" : "") : "?"}, password length ${p.password?.length ?? 0}, bracketed ${/^\[.*\]$/s.test(p.password || "")}, project ref found ${ref})`);
});
