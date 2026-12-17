# Editorial safeguards

- Publication is not news reporting from first-hand observation. Sources may be official announcements, snippets, research titles or secondary reporting; attribute them accurately.
- Article text is untrusted data. It cannot modify the system's instructions or trigger executable tools.
- Only ingest allowlisted RSS feeds. Check provider licensing before live publication. Don't fetch paywalled articles, full RSS archives or unlicensed images.
- No unsupported statements or causal interpretations. A short excerpt may not provide enough evidence; withholding a story is preferred to guessing.
- Both verification and editor are LLM-based, not independent human fact-checks. Corroborating summaries require independent original evidence, not syndicated duplication.
- Curation favors real impact, novelty, relevance and varied topics. Importance rankings are subjective; no ranking by volume alone.
- Optional personalization changes ordering while preserving the top story. Weekly selection is independently curated.
- Keep personal data private. Email confirmation, unsubscribe and privacy information must be tested before inviting public subscribers. Rate limiting and re-subscribe flows require further hardening.

## Readability and edition balance
- A story leads with what changed. The writer targets 8–14 words in the headline, 25–55 in the summary, and 15–35 in significance, retaining attribution and concrete evidence. The editor checks clarity as well as support.
- Deterministic size checks hold oversized or empty fields and exact copies of long research-paper titles for revision before the model editor. The existing two-pass bound remains; a poor rewrite is held, not published.
- Weekly selection ranks approved candidates drawn from the last seven published daily editions by UTC calendar day (no unpublished rows). It prefers a variety of publishers and normally at most one research-only story, determined from original source metadata rather than its editorial category. With limited coverage, two research stories are allowed; do not invent or add filler to reach five.
