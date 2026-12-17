# Single-agent vs multi-agent evaluation

Run `python -m signal_news.evaluation` with the configured free Groq model, or use the **Compare single and multi-agent editorial paths** GitHub workflow.

## Method
The same story evidence and model are passed to a one-call editorial baseline and the Research → Verification → Writer → Editor LangGraph, with at most one revision. Both are instructed to reject unsupported news and ignore instructions embedded in sources. The curation stage is held constant, so this tests the story-level graph, not edition ranking. No real news, database, email or paid fallback is involved.

Three fictional examples: a grounded software release, an unsupported rumor, and a release description containing an injected unsupported claim. Deterministic checks measure expected publish/hold behavior, whether citations refer to known sources, presence of simple required terms, and absence of prohibited terms. Call counts and elapsed time are logged. These terms are deliberately narrow checks, not comprehensive factuality or semantic accuracy. A held supported story counts as failure; a provider error is not counted as a successful abstention.

## Results
Initial live run pending. Do not claim superiority without the measured results. This is a tiny exploratory sample; repeated trials with a larger hand-reviewed test set are needed before making generalized claims.
