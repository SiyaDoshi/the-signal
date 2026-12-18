import Link from "next/link";
import { readerFromToken } from "../../lib/db";
import { PrefsForm } from "../components/prefs-form";

export const metadata = { title: "Your preferences" };
export const dynamic = "force-dynamic";

export default async function Preferences({ searchParams }: { searchParams: Promise<{ r?: string }> }) {
  const { r } = await searchParams;
  const reader = await readerFromToken(r);
  return (
    <main className="page">
      <section className="masthead"><div className="eyebrow">Your newsletter</div><h1>Preferences<span>.</span></h1></section>
      {reader ? (
        <PrefsForm mode="update" token={r} initial={reader} />
      ) : (
        <p className="day-line">Open this page from the link at the bottom of any email from The Signal. <Link href="/subscribe">Not subscribed yet?</Link></p>
      )}
    </main>
  );
}
