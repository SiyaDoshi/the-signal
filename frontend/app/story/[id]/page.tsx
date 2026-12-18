import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { story as getStory, timeline } from "../../../lib/db";
import { AskBox } from "../../components/ask";
import { TrustBadge, WhoAffects } from "../../components/story";

export const revalidate = 3600;

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const s = await getStory((await params).id);
  return s ? { title: s.headline, description: s.summary, openGraph: { title: s.headline, description: s.significance } } : {};
}

const day = (d: string) => new Date(d).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });

export default async function StoryPage({ params }: { params: Promise<{ id: string }> }) {
  const s = await getStory((await params).id);
  if (!s) notFound();
  const events = await timeline(s);
  const askEnabled = Boolean(process.env.GROQ_API_KEY) && !s.demo;
  return (
    <main className="page article">
      <p style={{ marginTop: 36 }} className="story-meta">
        <span className="eyebrow">{s.category}</span>
        <TrustBadge story={s} />
        <span className="muted small">{day(s.published_at)}</span>
      </p>
      <h1>{s.headline}</h1>
      <p className="what">{s.summary}</p>
      <p className="why"><strong>Why it matters.</strong> {s.significance}</p>
      <WhoAffects story={s} />
      {!!s.detail?.length && <div className="background">{s.detail.map((p, i) => <p key={i}>{p}</p>)}</div>}

      {events.length > 1 && (
        <>
          <h2 className="sub">How this story developed</h2>
          <ol className="timeline">
            {events.map((e) => (
              <li key={e.id} className={e.id === s.id ? "current" : ""}>
                <time>{day(e.published_at)}</time>
                <div>{e.id === s.id ? <b>{e.headline}</b> : <Link href={`/story/${e.id}`}>{e.headline}</Link>}</div>
              </li>
            ))}
          </ol>
        </>
      )}

      <h2 className="sub">Sources</h2>
      {s.sources.length ? (
        <ul className="source-list">
          {s.sources.filter((x) => /^https?:\/\//.test(x.url)).map((x) => (
            <li key={x.id}>
              <div className="kind">{x.publisher}{x.kind === "primary" || x.kind === "eng" ? " · original announcement" : ""}</div>
              <a href={x.url} target="_blank" rel="noopener noreferrer">{x.title} ↗</a>
            </li>
          ))}
        </ul>
      ) : <p className="muted">Illustrative preview: no sources.</p>}

      {askEnabled && <AskBox storyId={s.id} />}
      <p style={{ marginTop: 40 }}><Link className="button" href="/">← Today's edition</Link></p>
    </main>
  );
}
