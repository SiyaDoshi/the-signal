import { NextResponse } from "next/server";
import { live, rest } from "../../../lib/db";
import { tokenHash, validToken } from "../../../lib/token";

export async function POST(req: Request) {
  const form = await req.formData();
  const t = form.get("t");
  const url = new URL(req.url);
  if (!live || !validToken(t)) return NextResponse.redirect(new URL("/thanks?m=invalid", url), 303);
  await rest(`subscribers?token_hash=eq.${tokenHash(t)}&unsubscribed_at=is.null`, {
    method: "PATCH", body: JSON.stringify({ confirmed: true, waitlist: false }), headers: { Prefer: "return=minimal" },
  });
  return NextResponse.redirect(new URL("/thanks?m=confirmed", url), 303);
}
