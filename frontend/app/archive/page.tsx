import Link from "next/link";
import { archive } from "../../lib/db";

export const revalidate = 600;
export const metadata = { title: "Archive", description: "Every edition of The Signal." };

export default async function Archive({ searchParams }: { searchParams: Promise<{ kind?: string }> }) {
  const { kind } = await searchParams;
  const all = await archive();
  const list = all.filter((e) => !kind || e.kind === kind);
  const months = new Map<string, typeof list>();
  for (const e of list) {
    const key = new Date(e.date + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
    months.set(key, [...(months.get(key) || []), e]);
  }
  return (
    <main className="page">
      <section className="masthead">
        <div className="eyebrow">Archive</div>
        <h1>Every edition<span>.</span></h1>
        <div className="edition-meta">
          <span>{list.length} editions</span>
          <span className="switch">
            <Link aria-current={!kind ? "page" : undefined} href="/archive">All</Link>
            <Link aria-current={kind === "daily" ? "page" : undefined} href="/archive?kind=daily">Daily</Link>
            <Link aria-current={kind === "weekly" ? "page" : undefined} href="/archive?kind=weekly">Weekly</Link>
          </span>
        </div>
      </section>
      {[...months].map(([month, editions]) => (
        <section className="month" key={month}>
          <h2>{month}</h2>
          <ul className="archive-list">
            {editions.map((e) => (
              <li key={e.id}>
                <Link href={e.demo ? "/" : `/edition/${e.id}`}>
                  <span>
                    <time>{new Date(e.date + "T12:00:00Z").toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" })}</time>
                    <div className="kind">{e.kind}</div>
                  </span>
                  <span className="line">{e.day_line || `${e.title}: ${e.story_ids.length} stories`}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
