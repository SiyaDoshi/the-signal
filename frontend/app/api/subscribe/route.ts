import { NextResponse } from "next/server";
import { live, rest } from "../../../lib/db";
import { INTERESTS, ROLES, SITE } from "../../../lib/options";
import { allow, clientIp } from "../../../lib/limit";
import { hasSecret, readerToken, tokenHash } from "../../../lib/token";

const reply = (message: string, status = 200) => NextResponse.json({ message }, { status });

export async function POST(req: Request) {
  if (!allow("sub:" + clientIp(req), 5, 3600_000)) return reply("Too many attempts. Try again later.", 429);
  if (!live) return reply("Sign-up opens soon. Please check back.", 503);
  const body = await req.json().catch(() => ({}));
  const email = String(body.email || "").trim().toLowerCase();
  if (!/^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]{2,}$/.test(email) || email.length > 254) return reply("Enter a valid email address.", 422);
  if (!body.consent) return reply("Please confirm you'd like to receive the newsletter.", 422);
  const role = ROLES[body.role] ? body.role : "other";
  const interests = (Array.isArray(body.interests) ? body.interests : []).filter((i: string) => INTERESTS[i]).slice(0, 6);
  const frequency = ["daily", "weekly", "both"].includes(body.frequency) ? body.frequency : "daily";
  const field = String(body.field || "").slice(0, 60);

  const existing = await rest<{ email: string }[]>(`subscribers?select=email&email=eq.${encodeURIComponent(email)}&limit=1`, { cache: "no-store" });
  // Same answer either way so the form can't be used to discover who subscribes.
  const generic = "Thanks! Check your inbox for a confirmation email.";
  if (existing.length) return reply(generic);

  const token = readerToken(email);
  const open = process.env.SUBSCRIPTIONS_OPEN === "true" && process.env.RESEND_API_KEY && process.env.NEWSLETTER_FROM && hasSecret();
  const insert = (row: object) => rest("subscribers?on_conflict=email", {
    method: "POST", headers: { Prefer: "resolution=ignore-duplicates,return=minimal" }, body: JSON.stringify(row),
  });
  try {
    await insert({ email, role, field, interests, topics: [], frequency, token_hash: tokenHash(token), confirmed: false, waitlist: !open });
  } catch {
    // Database not migrated yet: keep the essentials so nobody's sign-up is lost.
    await insert({ email, topics: [], frequency: frequency === "weekly" ? "weekly" : "daily", token_hash: tokenHash(token), confirmed: false });
  }
  if (!open) return reply("You're on the list. We'll email you once to confirm when the first editions go out.");

  const link = `${SITE}/subscribe/confirm?t=${token}`;
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: process.env.NEWSLETTER_FROM, to: [email], subject: "Confirm your subscription to The Signal",
      text: `Confirm you'd like to receive The Signal: ${link}\n\nIf you didn't ask for this, ignore this email.`,
      html: `<p style="font:16px/1.6 Georgia,serif">Confirm you'd like to receive The Signal.</p><p><a href="${link}">Confirm subscription</a></p><p style="color:#666;font-size:13px">If you didn't ask for this, ignore this email.</p>`,
    }),
  });
  if (!res.ok) return reply("We couldn't send the confirmation email. Please try again later.", 503);
  return reply(generic);
}
