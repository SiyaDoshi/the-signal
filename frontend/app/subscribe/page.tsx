import { PrefsForm } from "../components/prefs-form";

export const metadata = { title: "Subscribe", description: "Get The Signal by email: the tech news that matters, explained." };

export default function Subscribe() {
  return (
    <main className="page">
      <section className="masthead">
        <div className="eyebrow">Free newsletter</div>
        <h1>Subscribe<span>.</span></h1>
        <p className="day-line">The tech news everyone in the industry needs, plus what matters for your work. About five minutes to read, or to listen.</p>
      </section>
      <PrefsForm mode="subscribe" />
    </main>
  );
}
