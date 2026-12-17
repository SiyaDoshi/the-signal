# The Signal.

A clean technology-industry briefing. One editorial story per event, original sources, daily and weekly editions, and optional newsletter preferences. The five-agent editorial system runs in a scheduled cloud job; the website and email delivery share the same compact story archive.

## Status
**Live V1 reader website**, built for a personal, free-tier prototype. Daily and weekly editions are published from approved stories; scheduled website updates are enabled. Public email signup and actual subscriber delivery are deliberately closed until sender-domain verification and consent/abuse review. A simulated Resend delivery has passed. The initial weekly archive is limited to launch stories.

- [Live website](https://the-signal-teal.vercel.app/)
- [Weekly edition](https://the-signal-teal.vercel.app/?edition=weekly)
- [Email newsletter preview](https://the-signal-teal.vercel.app/newsletter?kind=weekly)
- [Backend API health](https://the-signal-n4b6.onrender.com/health)
- [Workflow runs](https://github.com/SiyaDoshi/the-signal/actions)

Free hosted services may sleep or have quota limits. No paid fallback, commercial-use claim or guaranteed uptime.

## Start locally (optional)
- Python 3.12+: `cd backend && pip install -r requirements.txt && python -m pytest -q`
- API preview: `cd backend && uvicorn signal_news.api:app --reload`
- Web preview: `cd frontend && npm install && npm run dev`
- Pipeline preview: `cd backend && python -m signal_news.pipeline`

Production runs through GitHub Actions (batch), Render (FastAPI), Vercel (Next.js), Supabase (PostgreSQL + pgvector), Groq (generation), Gemini (embeddings) and Resend (email). The user's laptop never needs to stay awake.

## Project map
- `backend/signal_news/agents/`: five specialized AI roles
- `backend/signal_news/workflow.py`: LangGraph shared state and bounded repair loop
- `backend/signal_news/pipeline.py`: collection, curation, daily/weekly publication
- `backend/signal_news/store.py`: Supabase, RAG and storage
- `frontend/app/`: responsive editorial site and subscription flows
- `supabase/migrations/`: reproducible SQL schema
- `.github/workflows/`: CI and scheduled pipeline

Read [Architecture](docs/ARCHITECTURE.md), [Decisions](docs/DECISIONS.md), [Agents](docs/AGENTS.md), [Database](docs/DATABASE.md), [Deployment](docs/DEPLOYMENT.md), [Roadmap](docs/ROADMAP.md) and [Editorial safeguards](docs/EDITORIAL.md), [Testing](docs/TESTING.md), [Evaluation](docs/EVALUATION.md) and [Privacy and launch gates](docs/PRIVACY.md).
