# Repository instructions for coding agents

- The product is a premium, minimal technology briefing for India and USA readers; use the established editorial typography and quiet palette.
- Keep V1 within free tiers. Never add billing or paid API routes automatically. Stop on quota exhaustion rather than silently switch to a paid model.
- Do not commit actual credentials. GitHub Actions secrets are server-side; public frontend code must never receive a privileged Supabase key.
- Keep full article text transient. No bulk scraping or copyrighted article archives. No third-party image hotlinking without permission.
- Core AI architecture: five roles, LangGraph for bounded story collaboration, ordinary code for ingestion, clustering, scheduling, delivery, and ranking guards.
- Validate output structure and source IDs; AI cross-checking does not prove truth. Hold unsupported stories. Fictional fixtures must remain visibly marked and never be sent.
- Document meaningful decisions in docs/DECISIONS.md and update architecture, agent and schema notes alongside implementation.
- Run backend tests and frontend production build before changes are considered done. Add tests for new behavior; report any unverified live integrations honestly.
- Prefer clear functions and modules over unnecessary framework layers.
