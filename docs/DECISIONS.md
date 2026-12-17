# V1 progress

- [x] Repository-friendly folder structure
- [x] Typed models and configurable cloud provider adapters
- [x] RSS collection, deduplication and conservative clustering
- [x] Five agents and bounded LangGraph feedback loop
- [x] Compact Supabase schema, RLS, vector and lexical context retrieval
- [x] Daily edition, independent weekly selection
- [x] Editorial preview frontend, story pages, archive, newsletter form
- [x] Opt-in confirmation and separate gated delivery implementation
- [x] CI and scheduled workflow configuration
- [x] Apply database migration in user's new project (user confirmed SQL succeeded)
- [x] Probe expanded source coverage and observe free-tier quotas
- [ ] Complete source licensing review before commercial use or expansion
- [x] Successful real provider and database end-to-end run (two real stories published)
- [x] Deploy Render backend (free service; deployment logs confirmed)
- [x] Deploy Vercel frontend and test production reading routes
- [x] Verify full five-story daily and weekly selection (both published and visible)
- [x] Publish initial weekly issue, test expanded sources and Resend simulation (5 weekly stories; 62 sources probed; 17 tests passed)
- [x] Enable automatic daily and weekly website publication by default (first scheduled run still needs observation)
- [x] Render read-only newsletter preview using the delivery template
- [ ] Verify a sender domain and configure public opt-in; enable real delivery only after privacy/abuse review
- [x] Run initial synthetic single-agent vs multi-agent evaluation (see EVALUATION.md)
- [ ] Larger human-reviewed quality benchmark, stronger event clustering, trend synthesis and long-run metrics (post-V1 improvements)
- [ ] Review privacy, abuse protection, performance and accessible responsive reading UI in production

## Newsletter visual design
The browser preview and outgoing email share one image-free editorial template: an ivory paper surface, burgundy masthead accent, human-readable issue date and story count, prominent lead story, and a clearly labeled significance block for every story. All five stories retain full summaries, detail links and up to two original sources. Inline styling and presentation tables avoid external fonts, images, tracking and unnecessary client-side code; the design stays readable on narrow screens. Demo content is explicitly marked and rejected by the actual delivery renderer. No new service or paid feature is required. Inbox-client rendering still needs a real mail test after a verified sender is available.

## Readable, balanced editions
Keep the current five-agent workflow and free-tier budget. Refine the writer and editor instructions instead of adding another model call or a rewriting service; deterministic readability checks feed into the existing bounded revision loop. Weekly selection draws exclusively from daily edition membership, ranks up to ten approved choices, and applies simple source-diversity/research caps. Aim for five meaningful stories, but allow a shorter issue when there are not enough curated candidates. Previously published editions remain unchanged. No schema/API change.
