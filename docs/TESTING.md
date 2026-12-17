# Verification

Initial local verification:
- Backend: 8 mocked/unit tests passed (citation validation, duplicate grouping, agent feedback loop, preview API, personalization and token hashing).
- Demo batch: passed, generates 5 fictional stories without external credentials or database writes.
- Next.js production build: passed, including route generation and TypeScript checks.
- Browser visual smoke test: not completed because the execution environment did not contain a working Chromium binary. Live browser review remains required after deployment.
- Real Supabase/LLM/RSS and email calls: not verified. The next gate is schema installation and a manual live job with source review.

## Deployment verification — December 16, 2026
- GitHub Actions Verify passed after the source-quality repair; 10 backend tests passed.
- One-time live integration smoke run 49984696441 collected 14 source items and published two stories to Supabase. Email delivery remained off. News quality and semantic retrieval still require systematic evaluation.
- Render build and startup succeeded, based on the deployment log supplied by the user. API health and daily edition were reported accessible by the user. Independent production browser checks remain pending.
- Frontend production build passed after changing the homepage default to Daily and displaying the actual story count.

Live browser QA: production homepage displayed the two real daily stories, a story detail and source link, archive and saved edition; Weekly had no published edition yet. Signup UI rendered; no email was entered or sent. Desktop layout inspected. Full mobile review, email delivery and weekly publication remain pending.

### Five-story integration
Launch completion run 49994962647: 13 tests passed; 32 recent source candidates collected; 5 approved stories published, weekly preview selected 5. The model hit temporary 429 rate limits and held unsupported stories. A subsequent live browser check confirmed all five stories visible. The initial cold request was slow; a warm page displayed successfully. Source diversity, weekly publication and Resend simulation are the next gates.

### Weekly and email simulator — launch integration
Run 50003676713 / job 154135796330 succeeded: 17 tests passed; all nine RSS feeds fetched, 62 recent items (including 7 Apple, 20 AWS, 1 NVIDIA); the first weekly edition selected five approved stories; Resend accepted the five-story HTML newsletter to its documented virtual recipient. No real recipients or subscriber writes. Initial weekly coverage is limited to the launch stories already published, not a full seven days of collection. The actual scheduled generation and genuine inbox/consent flow remain unverified.

Automatic-publication commit Verify run 50004253355 succeeded (19 backend tests; frontend production build). Live browser confirmed the weekly edition with five stories, loading state and newsletter preview showing all five stories, clickable original sources and detail links. Signup remains closed. Scheduled job's first actual cron execution is still pending.

Evaluation run 50004679666 completed with 20 tests passing. All synthetic cases executed with the configured Groq model; single-call path passed 1/3 and the story-level multi-agent graph passed 3/3. The multi-agent path took more calls and time; see EVALUATION.md for the limited scope and metrics.

### Newsletter design refinement
Updated the shared mail renderer with editorial hierarchy, accessible text links, safe source URL filtering, date formatting and an explicit fictional-preview guard. Added regression coverage for both preview and delivery HTML; real inbox-client rendering remains a launch gate.

### Editorial quality safeguards
New regression tests verify research classification by source, weekly publisher balance, deduplication/invalid IDs, weekly membership from published daily editions, headline length and verbatim-paper-title correction through the graph. The manually runnable editorial preview workflow samples at most two live RSS candidates using the existing free model, with no database writes or email. It is a smoke test of readability and gates, not a general factual-accuracy evaluation.

Read-only live editorial preview run 50007679179 (job 154149117035) succeeded: all nine feeds returned (46 recent items), 25 unit tests passed, two sampled drafts approved (an AWS ElastiCache update and an AI graph-planning paper). Word counts headline/summary/significance were 10/31/20 and 10/28/22 respectively. Temporary model rate limits recovered on the existing free provider. Neither story was published or emailed. Corresponding Verify run 50007679287 passed backend and frontend jobs. This is only a sample of two drafts, not a claim of comprehensive news coverage or accuracy.

The owner inbox test is deliberately separate from subscriptions and simulators: a private secret identifies one consenting Resend account email. The workflow must be manually confirmed or explicitly triggered after owner approval. A provider acceptance does not establish actual inbox receipt.
