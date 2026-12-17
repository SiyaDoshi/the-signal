# The Signal.

A clean technology-industry briefing. One editorial story per event, original sources, daily and weekly editions, and optional newsletter preferences. The five-agent editorial system runs in a scheduled cloud job; the website and email delivery share the same compact story archive.

## Status
Initial V1 scaffold with a working **fictional design preview**. Live processing and delivery are disabled until database setup, provider verification, source terms review and deployment are complete. No paid services are needed for development.

## Start locally (optional)
- Python 3.12+: `cd backend && pip install -r requirements.txt && python -m pytest -q`
- API preview: `cd backend && uvicorn signal_news.api:app --reload`
- Web preview: `cd frontend && npm install && npm run dev`
- Pipeline preview: `cd backend && python -m signal_news.pipeline`

Production runs through GitHub Actions (batch), Render (FastAPI) and Vercel (Next.js). The user's laptop never needs to stay awake.

## Project map
- `backend/signal_news/agents/`: five specialized AI roles
- `backend/signal_news/workflow.py`: LangGraph shared state and bounded repair loop
- `backend/signal_news/pipeline.py`: collection, curation, daily/weekly publication
- `backend/signal_news/store.py`: Supabase, RAG and storage
- `frontend/app/`: responsive editorial site and subscription flows
- `supabase/migrations/`: reproducible SQL schema
- `.github/workflows/`: CI and scheduled pipeline

Read [Architecture](docs/ARCHITECTURE.md), [Decisions](docs/DECISIONS.md), [Agents](docs/AGENTS.md), [Database](docs/DATABASE.md), [Deployment](docs/DEPLOYMENT.md), [Roadmap](docs/ROADMAP.md) and [Editorial safeguards](docs/EDITORIAL.md).
