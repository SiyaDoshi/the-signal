export const metadata = { title: "Confirm your subscription" };

export default async function Confirm({ searchParams }: { searchParams: Promise<{ t?: string }> }) {
  const { t = "" } = await searchParams;
  return (
    <main className="page">
      <section className="masthead"><h1>One last step<span>.</span></h1></section>
      <p className="day-line">Confirm that you want The Signal in your inbox.</p>
      <form method="post" action="/api/confirm" style={{ marginTop: 24 }}>
        <input type="hidden" name="t" value={t} />
        <button className="button filled">Confirm my subscription</button>
      </form>
    </main>
  );
}
