"use client";
import { useState } from "react";
import { INTERESTS, ROLES } from "../../lib/options";

type Props = {
  mode: "subscribe" | "update";
  token?: string;
  initial?: { role?: string; field?: string; interests?: string[]; frequency?: string };
};

export function PrefsForm({ mode, token, initial = {} }: Props) {
  const [interests, setInterests] = useState<string[]>(initial.interests || []);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const toggle = (key: string) =>
    setInterests((cur) => (cur.includes(key) ? cur.filter((k) => k !== key) : cur.length >= 6 ? cur : [...cur, key]));

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setStatus("");
    const body = {
      email: f.get("email"), role: f.get("role"), field: f.get("field"), frequency: f.get("frequency"), interests,
      r: token, consent: f.get("consent") === "on",
    };
    try {
      const res = await fetch(mode === "subscribe" ? "/api/subscribe" : "/api/preferences", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      const d = await res.json();
      setStatus(d.message || (res.ok ? "Saved." : "Something went wrong."));
    } catch {
      setStatus("Couldn't reach the service. Try again in a moment.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="form" onSubmit={submit}>
      {mode === "subscribe" && (
        <label className="field">Email
          <input type="email" name="email" required maxLength={254} autoComplete="email" placeholder="you@example.com" />
        </label>
      )}
      <fieldset>
        <legend>What do you do? <small>so "who it affects" and your section fit you</small></legend>
        <div className="options">
          {Object.entries(ROLES).map(([k, v]) => (
            <label className="option" key={k}><input type="radio" name="role" value={k} defaultChecked={initial.role === k} required /> {v}</label>
          ))}
        </div>
      </fieldset>
      <label className="field">Your field <span className="muted small" style={{ fontWeight: 400 }}>optional, e.g. backend, mobile, fintech, computer science</span>
        <input type="text" name="field" maxLength={60} defaultValue={initial.field || ""} />
      </label>
      <fieldset>
        <legend>Your interests <small>pick up to 6 for your "For your work" section ({interests.length}/6)</small></legend>
        <div className="options">
          {Object.entries(INTERESTS).map(([k, v]) => (
            <label className="option" key={k}><input type="checkbox" checked={interests.includes(k)} onChange={() => toggle(k)} /> {v}</label>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend>How often?</legend>
        <div className="options">
          {[["daily", "Daily, every morning"], ["weekly", "Weekly, on Sundays"], ["both", "Both"]].map(([k, v]) => (
            <label className="option" key={k}><input type="radio" name="frequency" value={k} defaultChecked={(initial.frequency || "daily") === k} /> {v}</label>
          ))}
        </div>
      </fieldset>
      {mode === "subscribe" && (
        <label className="option" style={{ alignItems: "flex-start" }}>
          <input type="checkbox" name="consent" required />
          <span className="small">Email me The Signal. I can unsubscribe with one click in any email. My email is used only to send the newsletter.</span>
        </label>
      )}
      <div><button className="button filled" disabled={busy}>{busy ? "Saving…" : mode === "subscribe" ? "Subscribe" : "Save preferences"}</button></div>
      {status && <p className="status" aria-live="polite">{status}</p>}
    </form>
  );
}
