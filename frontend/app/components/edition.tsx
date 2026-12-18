import Link from "next/link";
import type { Brief, Reader, Story } from "../../lib/types";
import { INTERESTS } from "../../lib/options";
import { StoryBlock } from "./story";
import { AudioPlayer } from "./audio";
import { CatchUp } from "./catchup";

export const longDate = (d: string) =>
  new Date(d + "T12:00:00Z").toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });

export function EditionView({ brief, reader, token, showSwitch = true, isLatest = false }: {
  brief: Brief; reader?: Reader | null; token?: string; showSwitch?: boolean; isLatest?: boolean;
}) {
  const { edition, stories } = brief;
  const byId = new Map(stories.map((s) => [s.id, s]));
  const sec = edition.sections || {};
  const pick = (ids?: string[]) => (ids || []).map((id) => byId.get(id)).filter(Boolean) as Story[];
  const essentials = sec.essentials ? pick(sec.essentials) : stories;
  const allWork = pick(sec.work);
  const interests = reader?.interests || [];
  const work = interests.length ? allWork.filter((s) => (s.interests || []).some((i) => interests.includes(i))).slice(0, 3) : allWork;
  const query = token ? `?r=${token}` : "";
  const weekly = edition.kind === "weekly";

  return (
    <main className="page">
      <section className="masthead">
        <div className="eyebrow">{weekly ? "The Weekly Edition" : "The Daily Edition"}</div>
        <h1>The Signal<span>.</span></h1>
        <div className="edition-meta">
          <span>{longDate(edition.date)}</span>
          <span>{essentials.length + work.length} stories</span>
          {showSwitch && (
            <span className="switch">
              <Link aria-current={!weekly ? "page" : undefined} href={`/${query}`}>Daily</Link>
              <Link aria-current={weekly ? "page" : undefined} href={`/?edition=weekly${token ? `&r=${token}` : ""}`}>Weekly</Link>
            </span>
          )}
        </div>
        {edition.day_line && <p className="day-line">{edition.day_line}</p>}
        {sec.audio?.url && <AudioPlayer url={sec.audio.url} duration={sec.audio.duration} chapters={sec.audio.chapters || []} />}
        {edition.demo && <p className="preview-note">Design preview with illustrative text. Live editions appear here once the pipeline publishes.</p>}
      </section>

      {isLatest && <CatchUp />}

      {sec.trend && (
        <section className="block">
          <div className="eyebrow">Trend of the week</div>
          <h2 style={{ fontSize: 26, marginTop: 8 }}>{sec.trend.title}</h2>
          <p className="text">{sec.trend.text}</p>
        </section>
      )}

      <h2 className="section-title">{weekly ? "The week's biggest stories" : "The essentials"}<small>for everyone in tech</small></h2>
      {essentials.map((s, i) => <StoryBlock key={s.id} story={s} lead={i === 0} query={query} />)}

      {edition.career_signal && (
        <section className="block">
          <div className="eyebrow">Career signal</div>
          <p className="text">{edition.career_signal}</p>
        </section>
      )}

      {sec.work && (
        <>
          <h2 className="section-title">
            For your work
            <small>{interests.length ? `from your interests: ${interests.map((i) => INTERESTS[i] || i).slice(0, 3).join(", ")}` : <>subscribers see the ones that match their interests</>}</small>
          </h2>
          {work.length ? work.map((s) => <StoryBlock key={s.id} story={s} compact query={query} />)
            : <p className="muted" style={{ marginTop: 16 }}>Nothing significant in your interests today. That's a good day.</p>}
        </>
      )}

      {!!sec.noticed?.length && (
        <>
          <h2 className="section-title">Also noticed</h2>
          <ul className="noticed">
            {sec.noticed.filter((n) => /^https?:\/\//.test(n.url)).map((n) => (
              <li key={n.url}><a href={n.url} target="_blank" rel="noopener noreferrer">{n.title}</a> <span>· {n.publisher}</span></li>
            ))}
          </ul>
        </>
      )}

      {!edition.demo && (
        <p className="small muted" style={{ marginTop: 40 }}>
          <Link href={`/edition/${edition.id}/how`} style={{ textDecoration: "underline" }}>How this edition was made</Link>: every event we looked at, what we picked or dropped, and why.
        </p>
      )}

      {!reader && (
        <section className="block" style={{ marginTop: 48 }}>
          <div className="eyebrow">In your inbox</div>
          <h2 style={{ fontSize: 28, margin: "8px 0" }}>The tech news that matters, every morning.</h2>
          <p className="muted">Five minutes to read, or listen. Tell us your role and interests and we'll add what matters for your work.</p>
          <p style={{ marginTop: 16 }}><Link className="button filled" href="/subscribe">Subscribe free</Link></p>
        </section>
      )}
    </main>
  );
}
