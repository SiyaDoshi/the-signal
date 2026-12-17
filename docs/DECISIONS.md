# Architecture decision log

| ID | Decision | Why / trade-off |
|---|---|---|
| ADR-001 | Technology-focused daily and weekly editions with optional topics | Clear audience; weekly curation is independent rather than collecting every daily item. |
| ADR-002 | Five agents, Curation at edition level; Research, Verification, Writer and Editor in LangGraph | Real editorial specialization with bounded feedback. One story is processed once, not separately per subscriber. |
| ADR-003 | Groq API by default, Gemini embeddings and alternate model provider | No local model downloads or charges by design; model and quota must be checked with actual account. No silent paid fallback. |
| ADR-004 | Direct HTTP model SDK-equivalent integrations, not additional LangChain wrappers | LangGraph already handles control flow. Extra framework abstraction is unnecessary for two HTTP providers. |
| ADR-005 | Supabase PostgreSQL + pgvector in Ireland | Existing familiar service, compact cloud storage. Secrets server-only, data API enabled, explicit grants, RLS. |
| ADR-006 | Canonical URL and strict title clustering with semantic RAG for historical context | Cheap conservative first pass; event clustering can improve with embeddings and evaluation. |
| ADR-007 | Persist only accepted stories, facts and source metadata, compact seen-source fingerprints, edition references | Avoid storing full articles or duplicates. No images hosted locally. |
| ADR-008 | Scheduled GitHub Actions, no Redis/Celery/Celery Beat initially | Avoid always-on background worker cost. Can change if traffic justifies queues. |
| ADR-009 | FastAPI + Next.js/TypeScript | Keep Python AI logic separate from reader UI. Server-only API proxy. |
| ADR-010 | Email opt-in instead of accounts initially | A newsletter need not force sign-up/login; full Supabase Auth can be added for account preferences if needed. |
| ADR-011 | Resend sending-only key and verified sender gate | Prevent unauthorized delivery and preserve zero-paid setup; actual domain ownership may cost money. |
| ADR-012 | Cloud hosting only when needed | Vercel/Render untouched until deploy. Preview first, live processing/manual verification second. |
| ADR-013 | No GraphRAG, MCP, A2A, Kubernetes, separate vector database, or extra services | They do not solve a current problem. |
| ADR-014 | Minimal typography-led UI, no third-party photos in initial preview | Respect licenses and improve readability. Add permitted editorial photos only when useful. |
| ADR-015 | Explicitly labeled demo content and fail-closed publication | No fabricated/unsupported news represented as real. |
| ADR-016 | Verification and editor flags plus deterministic citation ID validation | AI is not a fact-checking authority; require source evidence, withhold uncertain stories. |
| ADR-017 | Public repo, private secrets, read-only CI permissions | Free Actions; avoid secrets in source, public logs or preview. |
| ADR-018 | Human-readable documentation and mocked workflow tests | Reproducible, inspectable architecture, compare single/multi-agent approaches later. |

Status: proposed V1 decisions, initial code complete pending production verification. The 5-story cap is an implementation starting point, not a user-mandated maximum.

### Provider repair
The first live run (49982401860) reached Groq but returned HTTP 404 for the previously selected Llama 3.3 70B model. Groq's published free-tier model list now includes GPT-OSS 120B, while the Llama model is listed as Enterprise. Use `openai/gpt-oss-120b` by default; reduce curation input size, cap generation size, and retry short 429 delays. Do not switch to a paid tier. A narrowly scoped one-time integration workflow tests up to two approved stories on the repair commit, with delivery still disabled.

### Source-quality repair
The first model-repair smoke run (49984269921) reached the new Groq model but published zero stories: the review graph held both candidates. The initial RSS list also had two unavailable feeds. We narrowed sources to substantive first-party RSS and research abstracts, interleave publishers during curation, permit accurately attributed single-original-source announcements without claiming independent corroboration, and log count/status rather than raw prompts or secrets. A bounded backup candidate list allows rejected stories to be replaced without relaxing the evidence gate. Free-tier limit handling remains in force.

### Launch default
The homepage opens the daily edition because it is the first live edition available. Weekly remains explicitly selectable; show the actual story count, not a fixed reading-time estimate.

### Production QA and launch completion
Vercel production URL: https://the-signal-teal.vercel.app/. Verified the Daily homepage, story/source link rendering, archive, saved edition, weekly empty state and subscription controls in a live browser. Signup now reads a readiness boolean from the API and stays closed until email configuration exists, so we do not collect email addresses with no working sender. The mobile heading sizes were tightened to reduce wrapping/overflow risk. An explicit complete-daily mode can append approved stories to the incomplete initial smoke edition without replacing existing stories; routine scheduled generation remains idempotent. This mode is authorized only for the launch test before newsletter delivery is active. Weekly selection is capped at five and tested against existing stories without publishing prematurely.

### Launch content quality, latency and consent
The five-story daily launch run succeeded (49994962647) with 32 candidate sources, 13 tests, and five selected for the weekly preview. It encountered short free-model throttling; the pipeline withheld weak candidates rather than decrease the evidence threshold. The first five stories were visible on the live site. Three were narrow research preprints, which is too research-heavy for a general industry briefing. The curation candidate list now includes source dates/categories, prioritizes major industry developments, and limits new daily issues to one research-only story. Writer/editor instructions favor short, accessible, attributed headlines.

Add Apple Newsroom, AWS What's New, and NVIDIA Newsroom official RSS feeds for broader coverage. NVIDIA's published RSS terms restrict use to noncommercial informational use; this project remains a free personal prototype. Do not copy full source text or treat publicity as independently verified news. Full licensing review and independent news source coverage remain open. Official feed links: https://www.apple.com/newsroom/, https://aws.amazon.com/new/, https://www.nvidia.com/en-us/about-nvidia/rss/.

Edition story retrieval now uses one ordered Supabase read rather than N requests. The frontend distinguishes service errors from an unpublished edition, provides a retry/loading state, and permits a bounded cold-start wait. Free Render spin-down remains a limitation, not a failure of data storage.

Email testing uses Resend's documented virtual delivered@resend.dev address from onboarding@resend.dev, with a real rendered edition but no subscriber writes, real recipients, or production delivery. Signup now additionally requires SUBSCRIPTIONS_OPEN=true in Render; keep it false while the verified sender, consent handling and abuse controls are outstanding. Email sending remains separately gated. Deliver only editions dated today, not older issues after a failed generation.

### Launch scheduling and preview
After the successful five-story daily run and live weekly selection, enable scheduled website publication by default (daily at 03:17 UTC; weekly Sunday at 03:37 UTC). A repository variable ENABLE_NEWS_PIPELINE=false can pause scheduling. The email gate is unchanged and remains off. The verified simulator run (50003676713) collected 62 recent items, selected five weekly stories, and received Resend acceptance for an HTML email to a virtual address. Provide a public read-only newsletter preview from the actual mail template and clearly label it as such; include source links and story links, not tokens or subscriber data. A free provider's prolonged 429 response stops the batch rather than switching to paid inference. The first weekly edition is a launch selection from the available stories, not a full week of collection.
