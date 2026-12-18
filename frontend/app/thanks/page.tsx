import Link from "next/link";

const MESSAGES: Record<string, [string, string]> = {
  confirmed: ["You're in.", "Your first edition arrives tomorrow morning."],
  unsubscribed: ["You're unsubscribed.", "You won't receive any more emails. Thanks for reading."],
  feedback: ["Thank you.", "Your feedback helps decide what makes the cut."],
  invalid: ["That link didn't work.", "It may have expired. Use the latest link from your inbox."],
};

export default async function Thanks({ searchParams }: { searchParams: Promise<{ m?: string }> }) {
  const { m = "feedback" } = await searchParams;
  const [title, text] = MESSAGES[m] || MESSAGES.feedback;
  return (
    <main className="page">
      <section className="masthead"><h1>{title}</h1></section>
      <p className="day-line">{text}</p>
      <p style={{ marginTop: 24 }}><Link className="button" href="/">Read today's edition</Link></p>
    </main>
  );
}
