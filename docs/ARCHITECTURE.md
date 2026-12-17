# System architecture

## Product flow
Daily and weekly readers receive a concise digest spanning technology, AI, engineering, big tech, startups, security, research and business. Weekly editions independently select the biggest developments of the previous seven days. Major stories stay visible even when a subscriber prioritizes topics. Detailed stories and source links live on the web.

```mermaid
flowchart TD
  A[Approved RSS sources] --> B[Python ingestion]
  B --> C[Canonical URL deduplication and title clustering]
  C --> D[Curation agent]
  D --> E[Research agent]
  F[(Supabase consolidated story history)] -->|RAG| E
  E --> G[Verification agent]
  G --> H[Writer agent]
  H --> I[Editor agent]
  I -->|Revision needed; max two passes| E
  I -->|Approved| F
  F --> J[Daily and weekly editions]
  J --> K[FastAPI on Render]
  K --> L[Next.js on Vercel]
  J --> M[Resend delivery job]
  N[GitHub Actions scheduler] --> B
```

Research/verification/writing/editor nodes share LangGraph state. Curation operates across clusters before launching story-specific graphs, maximizing scarce calls and preventing weaker stories consuming quota. The weekly selector reuses curation against seven calendar days of published daily-edition membership, with deterministic research and publisher diversity guards. Embeddings are optional Gemini-generated 384-dimensional vectors; pgvector retrieval falls back to lexical overlap if unavailable. No knowledge graph, MCP or agent-to-agent network protocol is necessary.

## Boundaries
- GitHub Actions: collection and batch publication, no always-on worker.
- Render: web API only, no cron or model processing while asleep.
- Vercel: reader UI and server-only API proxy.
- Supabase: archived stories, references, editions, preference/consent and delivery ledger.
- Groq: agent generation; Gemini: embeddings or manually selected alternate generation.
- Resend: verified-sender email only; opt-in confirmation and unsubscribe.

## Operational constraints
A public hobby repository uses standard scheduled runners, but schedules may delay. Free hosting can sleep. Live jobs, subscriber signup and email delivery are separate explicit switches. Source URLs and publisher claims are evidence, not independent verification. Source extraction is limited to RSS headlines/descriptions; new daily issues contain at most one research-only story. The weekly selector uses up to five published stories, with a normal one-paper limit (two in a thin week) and no fabricated filler. Deterministic headline/summary/significance checks run before the editorial model review. Full source articles are not fetched unless permission and review are added later.
