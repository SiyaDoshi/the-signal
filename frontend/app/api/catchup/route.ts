import { NextResponse } from "next/server";
import { since } from "../../../lib/db";

export async function GET(req: Request) {
  const s = new URL(req.url).searchParams.get("since") || "";
  const rows = await since(s).catch(() => []);
  return NextResponse.json(rows.map((r) => ({ id: r.id, headline: r.headline })));
}
