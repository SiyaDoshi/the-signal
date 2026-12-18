export const metadata = { title: "Unsubscribe" };

export default async function Unsubscribe({ searchParams }: { searchParams: Promise<{ r?: string }> }) {
  const { r = "" } = await searchParams;
  return (
    <main className="page">
      <section className="masthead"><h1>Unsubscribe<span>.</span></h1></section>
      <p className="day-line">You'll stop receiving The Signal. You can come back any time.</p>
      <form method="post" action="/api/unsubscribe" style={{ marginTop: 24 }}>
        <input type="hidden" name="r" value={r} />
        <button className="button filled">Unsubscribe</button>
      </form>
    </main>
  );
}
