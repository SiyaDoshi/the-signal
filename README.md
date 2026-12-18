# The Signal.

The tech news that matters, explained. A calm daily and weekly newsletter for people who work in technology: what happened, why it matters, who it affects, with every claim cited and a five-minute audio version.

- Website: https://the-signal-teal.vercel.app — today's edition, weekly edition, archive, story pages, signup
- How each edition was made: `/edition/<id>/how` lists every event considered, what was picked or dropped, and why
- Newsletter as emailed: `/newsletter?kind=daily`

## How it works
1. **Collect** (code): ~50 sources (tech press, company announcements, engineering blogs, security, regional press) plus Techmeme and the Hacker News front page. Every 4 hours a light job records when items first appear, to measure momentum.
2. **Cluster and score** (code): articles about the same event are grouped (embeddings + name overlap). Each event gets a transparent score: independent outlets, Techmeme listing, HN points, momentum, first-party confirmation.
3. **Five agents** (LangGraph): Scout tags and filters routine items → Editor-in-chief picks essentials, "For your work" and "Also noticed" → Reporter reads the full articles (in memory only) and writes each story → Fact-checker on a different model checks every claim (one rewrite, then hold) → Producer writes the audio script.
4. **Publish**: stories and editions go to Supabase; the website reads them directly; Kokoro (open-source voice) narrates the edition in GitHub Actions.
5. **Evaluate**: each daily run also asks a single model to do the whole job on the same events and has an independent model judge both. Results are on the edition's "how it was made" page.

## Stack
GitHub Actions (pipeline, audio) · Python + LangGraph · Groq (agents) · Gemini (embeddings) · Kokoro TTS · Supabase (Postgres, pgvector, storage) · Next.js on Vercel · Resend (email, off until launch). All free tiers.

## Run locally
- Backend: `cd backend && pip install -r requirements.txt && pytest -q`; dry run without writing: `python -m signal_news.pipeline daily --dry-run` (needs GROQ_API_KEY)
- Web: `cd frontend && npm install && npm run dev` (shows a labelled design preview without Supabase variables)

See [docs/](docs/) for architecture, agents, database, deployment, evaluation and decisions.
