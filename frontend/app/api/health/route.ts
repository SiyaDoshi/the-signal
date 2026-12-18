import { NextResponse } from "next/server";
import { mode, rest } from "../../../lib/db";
import migration from "../../../lib/migrate-status.json";

export const dynamic = "force-dynamic";

/** Which settings the site sees, as yes/no only. Never returns values. */
export async function GET() {
  let schema: "current" | "pending" | "unknown" = "unknown";
  if (mode === "supabase") {
    try {
      await rest("editions?select=sections,day_line,log&limit=1", { cache: "no-store" });
      schema = "current";
    } catch {
      schema = "pending";
    }
  }
  const has = (...names: string[]) => names.some((n) => Boolean(process.env[n]));
  return NextResponse.json({
    mode,
    schema,
    migration,
    supabase_url: has("SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_URL"),
    supabase_secret: has("SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY"),
    database_url: has("SUPABASE_DB_URL", "POSTGRES_URL_NON_POOLING", "POSTGRES_URL"),
    backend_url: has("BACKEND_URL"),
    subscription_secret: has("SUBSCRIPTION_SECRET"),
    resend: has("RESEND_API_KEY"),
    groq: has("GROQ_API_KEY"),
  });
}
