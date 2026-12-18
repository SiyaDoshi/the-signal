import { NextResponse } from "next/server";
import { live, rest } from "../../../lib/db";
import { tokenHash, validToken } from "../../../lib/token";

// Handles both the page's form and one-click unsubscribe (RFC 8058) from mail clients.
export async function POST(req: Request) {
  const url = new URL(req.url);
  let r: unknown = url.searchParams.get("r");
  const oneClick = Boolean(r);
  if (!r) r = (await req.formData().catch(() => null))?.get("r");
  if (!live || !validToken(r)) {
    return oneClick ? new NextResponse("Invalid link", { status: 400 }) : NextResponse.redirect(new URL("/thanks?m=invalid", url), 303);
  }
  await rest(`subscribers?token_hash=eq.${tokenHash(r)}`, {
    method: "PATCH", body: JSON.stringify({ confirmed: false, unsubscribed_at: new Date().toISOString() }), headers: { Prefer: "return=minimal" },
  });
  return oneClick ? new NextResponse("Unsubscribed") : NextResponse.redirect(new URL("/thanks?m=unsubscribed", url), 303);
}
