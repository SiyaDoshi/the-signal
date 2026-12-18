"use client";
import { useEffect, useState } from "react";

type Item = { id: string; headline: string };
const KEY = "signal:last-visit";

/** "Catch me up": if you've been away 3+ days, the biggest stories since your last visit. */
export function CatchUp() {
  const [items, setItems] = useState<Item[]>([]);
  const [since, setSince] = useState("");
  useEffect(() => {
    const today = new Date().toISOString().slice(0, 10);
    const last = localStorage.getItem(KEY);
    localStorage.setItem(KEY, today);
    if (!last) return;
    const days = (Date.parse(today) - Date.parse(last)) / 86400000;
    if (days < 3 || days > 60) return;
    setSince(last);
    fetch(`/api/catchup?since=${last}`).then((r) => (r.ok ? r.json() : [])).then(setItems).catch(() => {});
  }, []);
  if (!items.length) return null;
  const label = new Date(since + "T12:00:00Z").toLocaleDateString("en", { month: "long", day: "numeric" });
  return (
    <aside className="catchup">
      <div className="eyebrow">Catch me up</div>
      <p className="small muted">The biggest stories since your last visit on {label}.</p>
      <ol>{items.map((s) => <li key={s.id}><a href={`/story/${s.id}`}>{s.headline}</a></li>)}</ol>
      <button className="chip" onClick={() => setItems([])}>Dismiss</button>
    </aside>
  );
}
