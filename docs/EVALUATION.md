# Evaluation: five agents vs a single model

Every daily run (unless disabled) compares the newsroom with a single model given the same events:
- **Single model**: one call to the same large model that picks and writes the whole edition from the same top 25 events.
- **Judge**: a model used by neither system (default `qwen/qwen3.8-27b`) rates each pick's importance and checks each claim against the cited article text.
- **Metrics**: reference events covered (events Techmeme listed, HN voted 200+, or 3+ outlets covered), picks judged minor, claims supported, duplicates, model calls, tokens and seconds.
- **Remove-one-agent view** from the same run: routine items the Scout removed from the top 30, issues the Fact-checker raised and stories it held.

Results appear on each edition's "How this edition was made" page and in the workflow summary. They accumulate day by day; judge scores are model judgments, so treat them as indicators and spot-check by hand.

The earlier three-case synthetic comparison (Dec 17, 2026) has been retired in favour of real days.
