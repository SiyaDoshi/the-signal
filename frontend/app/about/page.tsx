import Link from "next/link";

export const metadata = { title: "How it works", description: "How The Signal finds, checks and writes the news." };

export default function About() {
  return (
    <main className="page">
      <section className="masthead">
        <div className="eyebrow">How it works</div>
        <h1>How The Signal is made<span>.</span></h1>
        <p className="day-line">An editorial team of five AI agents, with ordinary code for everything that can be checked mechanically. No ads, no tracking pixels.</p>
      </section>
      <div className="prose" style={{ marginTop: 32 }}>
        <h2>Where we look</h2>
        <p>About 50 sources: independent tech press (TechCrunch, The Verge, Ars Technica, Wired, MIT Technology Review, BBC, The Guardian, Bloomberg, The Register and others), company and lab announcements (OpenAI, Google, DeepMind, Microsoft, Meta, Apple, NVIDIA, AWS, GitHub, Hugging Face), engineering blogs (Cloudflare, Netflix, Uber, Stripe, Meta), security outlets, regional tech press, and two signals of what people are paying attention to: Techmeme and the Hacker News front page.</p>
        <h2>How we decide what matters</h2>
        <p>Articles about the same event are grouped together. Each event gets a transparent score: how many independent outlets covered it, whether Techmeme listed it, Hacker News votes, whether it's gaining coverage quickly, and whether the company itself confirmed it. Then the editors decide. Every edition links to a page showing every event we considered, what we picked or dropped, and why.</p>
        <h2>The newsroom</h2>
        <ul>
          <li><b>Scout</b> reads every event and filters out routine releases, promotions and how-tos.</li>
          <li><b>Editor-in-chief</b> decides what everyone needs to know, what belongs in "For your work", and what gets one line. The number of stories follows the news; quiet days are short.</li>
          <li><b>Reporter</b> reads the original articles and writes each story: what happened, why it matters, who it affects.</li>
          <li><b>Fact-checker</b>, running on a different AI model, checks every claim against the articles. Stories that fail twice are held, not published.</li>
          <li><b>Producer</b> turns the edition into a calm five-minute audio briefing.</li>
        </ul>
        <h2>Trust labels</h2>
        <p><b>Confirmed</b>: the company or organisation itself announced it. <b>Reported by N outlets</b>: independent outlets reported it. <b>Single report</b>: one outlet so far. <b>Disputed</b>: sources disagree. Every story links its sources, original announcement first.</p>
        <h2>What we don't do</h2>
        <p>We don't store the articles we read, track opens or sell data. AI checks are not human fact-checking, so we label how well-sourced each story is and link the originals.</p>
      </div>
      <p style={{ marginTop: 32 }}><Link className="button filled" href="/subscribe">Subscribe free</Link></p>
    </main>
  );
}
