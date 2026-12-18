import { NextResponse } from "next/server";
import { latest } from "../../../lib/db";

export const revalidate = 300;

/** The latest daily edition with its stories, as public JSON (what the edition page shows). */
export async function GET() {
  const brief = await latest("daily");
  if (!brief) return NextResponse.json({ edition: null, stories: [] }, { status: 404 });
  const { log, ...edition } = brief.edition as typeof brief.edition & { log?: unknown };
  void log;
  return NextResponse.json({ edition, stories: brief.stories.map(({ ...s }) => { delete (s as Record<string, unknown>).embedding; return s; }) });
}
