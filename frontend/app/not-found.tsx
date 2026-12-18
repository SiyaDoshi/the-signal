import Link from "next/link";
export default function NotFound() {
  return (
    <main className="page">
      <section className="masthead"><h1>Not found.</h1></section>
      <p className="day-line">That page isn't in the archive.</p>
      <p style={{ marginTop: 24 }}><Link className="button" href="/">Back to today's edition</Link></p>
    </main>
  );
}
