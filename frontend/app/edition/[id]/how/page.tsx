import Link from "next/link";
import { notFound } from "next/navigation";
import { editionById } from "../../../../lib/db";
import { longDate } from "../../../components/edition";

export const revalidate = 3600;
export const metadata = { title: "How this edition was made" };

export default async function How({ params }: { params: Promise<{ id: string }> }) {
  const brief = await editionById((await params).id);
  if (!brief) notFound();
  const log = brief.edition.log || {};
  const ev = log.evaluation;
  return (
    <main className="page wide">
      <section className="masthead">
        <div className="eyebrow">Behind the edition</div>
        <h1 style={{ fontSize: "clamp(36px,6vw,54px)" }}>How the {longDate(brief.edition.date)} edition was made</h1>
        <p className="day-line">
          {log.collected ?? "?"} items from {log.feeds_ok ?? "?"} sources became {log.events ?? "?"} events.
          {" "}{log.published ?? brief.stories.length} were published{log.held ? `, ${log.held} held back by the fact-checker` : ""}.
        </p>
      </section>
      {!log.candidates?.length && <p style={{ marginTop: 24 }} className="muted">This edition was made before run logs were recorded.</p>}
      {!!log.candidates?.length && (
        <>
          <h2 className="section-title">Every shortlisted event<small>ranked by outside signals, then judged by the Editor-in-chief</small></h2>
          <div style={{ overflowX: "auto" }}>
            <table className="log-table">
              <thead><tr><th>Score</th><th>Event</th><th className="hide-sm">Signals</th><th>Decision</th><th>Outcome</th></tr></thead>
              <tbody>
                {log.candidates.map((c, i) => (
                  <tr key={i}>
                    <td className="num">{c.score}</td>
                    <td>{c.title}<div className="small muted">{c.sources.join(", ")}</div></td>
                    <td className="hide-sm">
                      <span className="pill">{c.outlets} outlets</span>
                      {c.techmeme && <span className="pill yes">Techmeme</span>}
                      {c.hn_points > 0 && <span className="pill">HN {c.hn_points}</span>}
                      {c.momentum > 0 && <span className="pill yes">+{c.momentum} in 8h</span>}
                      {c.routine && <span className="pill">routine</span>}
                    </td>
                    <td><b>{c.decision}</b><div className="small muted">{c.reason}</div></td>
                    <td className="small">{c.outcome}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {ev && (
        <>
          <h2 className="section-title">Five agents vs a single model<small>same events, judged by an independent model</small></h2>
          <div style={{ overflowX: "auto" }}>
            <table className="log-table">
              <thead><tr><th>System</th><th>Stories</th><th>Reference events covered</th><th>Judged minor</th><th>Claims supported</th><th>Duplicates</th><th>Model calls</th><th>Seconds</th></tr></thead>
              <tbody>{ev.systems.map((s) => (
                <tr key={s.system}><td>{s.system}</td><td className="num">{s.stories}</td><td className="num">{s.reference_covered}</td><td className="num">{s.minor_picks}</td><td className="num">{s.claims_supported}</td><td className="num">{s.duplicates}</td><td className="num">{s.calls}</td><td className="num">{s.seconds}</td></tr>
              ))}</tbody>
            </table>
          </div>
          <p className="small muted" style={{ marginTop: 12 }}>
            Scout filtered {ev.ablation.scout_removed_from_top30} routine items from the top 30; the Fact-checker raised {ev.ablation.checker_issues_caught} issues.
            Reference events are those Techmeme listed, Hacker News voted above 200, or 3+ outlets covered.
          </p>
        </>
      )}
      {log.usage && (
        <p className="small muted" style={{ marginTop: 24 }}>
          Model use: {Object.entries(log.usage).map(([k, v]) => `${k} ${v.calls} calls`).join(", ")}. Run time {log.minutes ?? "?"} min.
          {log.feeds_failed?.length ? ` Sources unavailable this run: ${log.feeds_failed.join(", ")}.` : ""}
        </p>
      )}
      <p style={{ marginTop: 32 }}><Link className="button" href={`/edition/${brief.edition.id}`}>Back to the edition</Link></p>
    </main>
  );
}
