# Repository instructions for coding agents

- The product is a premium, calm technology newsletter for a global audience of people who work in tech. Keep the editorial typography (Newsreader + Inter) and the quiet ivory/burgundy palette.
- Free tiers only. Never add billing or paid APIs. Stop on quota exhaustion rather than switch to a paid model.
- Never commit credentials. The Supabase secret key is server-only; never expose it to client components.
- Article text is read transiently and never stored. No bulk scraping, archives of articles, or hotlinked images. Respect robots.txt and skip paywalled sources.
- Architecture: five agents (Scout, Editor-in-chief, Reporter, Fact-checker, Producer) orchestrated with LangGraph; ordinary code for collection, clustering, scoring, citation checks, trust labels, rendering and delivery. Don't add frameworks for show.
- Validate structured output and source IDs in code. AI checks aren't proof: hold stories that fail, label how well-sourced each story is.
- Record meaningful decisions in docs/DECISIONS.md and keep docs/ARCHITECTURE.md, docs/AGENTS.md and docs/DATABASE.md current.
- Run `pytest` in backend and `npm run build` in frontend before considering work done. Add tests for new behaviour. Report unverified live integrations honestly.
