# Editorial agents

| Agent | File | Input | Output |
|---|---|---|---|
| Curation | agents/curation.py | candidate events + evidence snippets | Ranked selection, category, importance, depth |
| Research | agents/research.py | source excerpts, retrieved earlier stories, revision feedback | Claims, source IDs, gaps |
| Verification | agents/verification.py | claims and actual supplied excerpts | Supported/reported/disputed/unverified claim status |
| Writer | agents/writer.py | validated evidence and editorial choices | Headline, summary, significance, detail and citations |
| Editor | agents/editor.py | draft and reviewed facts | Approval or actionable feedback |

Files are under backend/signal_news/agents. Every agent uses the replaceable LLM adapter (llm.py) and Pydantic output validation (models.py). News collection is code, not an agent. The curation agent does not claim a global objective importance score: impact, novelty, relevance, source quality and variety are editorial criteria.

## How they collaborate
The edition-level Curation Agent chooses unique event clusters, prioritizing major industry news over niche preprints, before costly per-story work. LangGraph runs Research -> Verification -> Writer -> Editor. Verification marks unsupported facts. Valid source-ID and basic readability checks are deterministic; invalid references or no evidence lead to rejection. Editor can send feedback back to Research, with at most two attempts total. Unapproved stories are skipped. Historical RAG results are background only; never cite them as proof of current claims.

The weekly job independently chooses up to five existing published daily-edition story IDs, with publisher and research diversity guards; it does not rerun or duplicate the text. Trend synthesis and broader cross-source trend evaluation remain a follow-up.

## Evaluation
Run backend unit tests with a fake LLM. The bounded [evaluation harness](EVALUATION.md) compares single-pass and multi-agent story workflows on expected publish/hold behavior, simple content constraints, citation IDs, model calls and latency with three synthetic cases. Mock tests do not establish real-world news accuracy; a larger manually assessed benchmark is future work.
