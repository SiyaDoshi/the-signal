"use client";
export default function Error({ reset }: { reset: () => void }) {
  return (
    <main className="page">
      <section className="masthead"><h1>Something went wrong.</h1></section>
      <p className="day-line">The archive couldn't be reached just now.</p>
      <p style={{ marginTop: 24 }}><button className="button" onClick={reset}>Try again</button></p>
    </main>
  );
}
