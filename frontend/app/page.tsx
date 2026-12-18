import { latest, readerFromToken } from "../lib/db";
import { EditionView } from "./components/edition";

export const revalidate = 300;

export default async function Home({ searchParams }: { searchParams: Promise<{ edition?: string; r?: string }> }) {
  const params = await searchParams;
  const kind = params.edition === "weekly" ? "weekly" : "daily";
  const [brief, reader] = await Promise.all([latest(kind), readerFromToken(params.r)]);
  if (!brief) {
    return (
      <main className="page">
        <section className="masthead"><h1>The Signal<span>.</span></h1></section>
        <p className="day-line">The first {kind} edition is being written. Check back soon.</p>
      </main>
    );
  }
  return <EditionView brief={brief} reader={reader} token={reader ? params.r : undefined} isLatest />;
}
