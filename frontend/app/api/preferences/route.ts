import { NextResponse } from "next/server";
import { live, rest } from "../../../lib/db";
import { INTERESTS, ROLES } from "../../../lib/options";
import { tokenHash, validToken } from "../../../lib/token";

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  if (!live || !validToken(body.r)) return NextResponse.json({ message: "This link isn't valid." }, { status: 400 });
  const data = {
    role: ROLES[body.role] ? body.role : "other",
    field: String(body.field || "").slice(0, 60),
    interests: (Array.isArray(body.interests) ? body.interests : []).filter((i: string) => INTERESTS[i]).slice(0, 6),
    frequency: ["daily", "weekly", "both"].includes(body.frequency) ? body.frequency : "daily",
  };
  await rest(`subscribers?token_hash=eq.${tokenHash(body.r)}`, { method: "PATCH", body: JSON.stringify(data), headers: { Prefer: "return=minimal" } });
  return NextResponse.json({ message: "Saved. Your next edition will reflect these preferences." });
}
