import Link from "next/link";
import type { Story } from "../../lib/types";

export function TrustBadge({ story }: { story: Story }) {
  if (!story.trust?.text) return null;
  const titles: Record<string, string> = {
    confirmed: "The company or organisation itself announced this.",
    reported: "Reported independently by several outlets.",
    single: "Only one outlet has reported this so far.",
    disputed: "Sources disagree about the core facts.",
  };
  return <span className={`trust ${story.trust.label || ""}`} title={titles[story.trust.label || ""]}>{story.trust.text}</span>;
}

export function WhoAffects({ story }: { story: Story }) {
  if (!story.who_affects?.length) return null;
  return (
    <div className="who">
      <h3>Who it affects</h3>
      <ul>{story.who_affects.map((a) => <li key={a.group}><b>{a.group}:</b> {a.effect}</li>)}</ul>
    </div>
  );
}

export function Sources({ story, limit = 3 }: { story: Story; limit?: number }) {
  const list = story.sources.filter((s) => /^https?:\/\//.test(s.url)).slice(0, limit);
  if (!list.length) return null;
  return (
    <span className="sources">
      {list.map((s, i) => (
        <span key={s.id}>{i > 0 && " · "}<a href={s.url} target="_blank" rel="noopener noreferrer">{s.publisher}</a></span>
      ))}
    </span>
  );
}

export function StoryBlock({ story, lead = false, compact = false, query = "" }: { story: Story; lead?: boolean; compact?: boolean; query?: string }) {
  const href = `/story/${story.id}${query}`;
  return (
    <article className={`story${lead ? " lead" : ""}${compact ? " compact" : ""}`} id={story.id}>
      <div className="story-meta">
        <span className="eyebrow">{story.category}</span>
        {story.event_id && story.event_id !== story.id && <span className="update-tag" title="A development in a story we covered before">Update</span>}
        <TrustBadge story={story} />
      </div>
      <h2><Link href={href}>{story.headline}</Link></h2>
      <p className="what">{story.summary}</p>
      <p className="why"><strong>Why it matters.</strong> {story.significance}</p>
      {!compact && <WhoAffects story={story} />}
      <div className="story-foot">
        <Link className="more" href={href}>Read more →</Link>
        <Sources story={story} />
      </div>
    </article>
  );
}
