# Agents

| Agent | Model (default) | When | Job | Why it is its own agent |
|---|---|---|---|---|
| Scout | llama-3.1-8b-instant | per edition, batches of 35 | Category, interests, event type, routine flag for every event | Cheap model sorts 100+ events so the big model's quota goes to judgment and writing |
| Editor-in-chief | gpt-oss-120b | per edition (plan + final pass), weekly | Essential / For your work / Also noticed / skip with reasons; day line; order; weekly trend and career signal | Only role that sees the whole edition at once |
| Reporter | gpt-oss-120b | per story | Reads 2–3 full articles transiently; writes headline, what happened, why it matters, who it affects, background, cited claims | Core writing from real evidence |
| Fact-checker | llama-3.3-70b-versatile (different family) | per story | Checks each claim against the cited text; flags hype and disputes; one rewrite then hold | A different model catches what the writer misses |
| Producer | gpt-oss-20b | per edition | Spoken script for the whole edition, one segment per story | Writing for the ear differs from writing for the page |

Code, not agents: collection, clustering, scoring, citation validation, word-length checks, trust labels (confirmed / reported by N / single / disputed), rendering, delivery.

Models are configurable via `SCOUT_MODELS`, `EDITOR_MODELS`, `REPORTER_MODELS`, `CHECKER_MODELS`, `PRODUCER_MODELS`, `JUDGE_MODELS` (comma-separated fallbacks).
