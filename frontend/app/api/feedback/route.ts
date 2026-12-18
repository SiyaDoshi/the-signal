import { NextResponse } from "next/server";
import { live, rest } from "../../../lib/db";
import { tokenHash, validToken } from "../../../lib/token";

export async function GET(req: Request) {
  const url = new URL(req.url);
  const e = url.searchParams.get("e") || "";
  const r = url.searchParams.get("r");
  const useful = url.searchParams.get("u") === "1";
  if (live && validToken(r) && /^(daily|weekly)-\d{4}-\d{2}-\d{2}$/.test(e)) {
    await rest("feedback?on_conflict=edition_id,voter", {
      method: "POST", headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
      body: JSON.stringify({ edition_id: e, voter: tokenHash("feedback:" + r), useful }),
    }).catch(() => null);
  }
  return NextResponse.redirect(new URL("/thanks?m=feedback", url), 303);
}
