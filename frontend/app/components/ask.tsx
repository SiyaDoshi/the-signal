"use client";
import { useState } from "react";

const SUGGESTIONS = ["Explain this simply", "What does this mean for students?", "What does this mean for engineers?", "What happened before this?"];

export function AskBox({ storyId }: { storyId: string }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(q: string) {
    if (!q.trim() || busy) return;
    setBusy(true);
    setAnswer("");
    try {
      const r = await fetch("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ story_id: storyId, question: q }) });
      const d = await r.json();
      setAnswer(d.answer || d.message || "No answer available.");
    } catch {
      setAnswer("Couldn't reach the service. Try again in a moment.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="ask" aria-label="Ask about this story">
      <div className="eyebrow">Ask about this story</div>
      <p className="small muted">Answers come only from this story's sources. If they don't say, it will tell you.</p>
      <div className="chips">{SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => { setQuestion(s); void ask(s); }}>{s}</button>)}</div>
      <form onSubmit={(e) => { e.preventDefault(); void ask(question); }}>
        <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={300} placeholder="Your question" aria-label="Your question" />
        <button className="button" disabled={busy}>{busy ? "Thinking…" : "Ask"}</button>
      </form>
      {answer && <p className="answer" aria-live="polite">{answer}</p>}
    </section>
  );
}
