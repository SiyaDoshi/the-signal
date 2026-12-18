# Architecture

```
GitHub Actions (cron)
  observe (every 4h) ── collect ──> observed_items (first-seen times, 4-day retention)
  daily / weekly ──> collect ─> cluster ─> score ─> LangGraph edition graph ─> Supabase
                                               Scout → Editor-in-chief → [Reporter ⇄ Fact-checker] per story → final pass → Producer
                     ├─ audio job: Kokoro TTS → MP3 → Supabase Storage (30 days) → edition.sections.audio
                     ├─ email preview → Supabase Storage
                     └─ delivery (only when ENABLE_EMAIL_DELIVERY=true)
Vercel (Next.js) ── reads Supabase server-side ── editions, stories, archive, signup, preferences, Ask, RSS
```

- **Collection** (`ingest.py`, `sources.py`): RSS/Atom feeds fetched in parallel, URLs canonicalised, Techmeme items resolved to the original article, HN points attached. A broken feed is logged and skipped.
- **Clustering** (`clustering.py`): Gemini embeddings (384-d) with cosine ≥ 0.84 plus a shared-name guard; word-overlap fallback without embeddings.
- **Scoring** (`scoring.py`): transparent weights; routine items (Scout) are penalised. The score shortlists; the Editor-in-chief decides.
- **Continuity**: each event is matched against the last 30 days of stories (`match_stories`); matches share an `event_id`, which powers timelines and "Update" tags, and the Reporter is told what was covered before.
- **Web**: Next.js server components query Supabase with the service key (server only). Pages revalidate every 5–60 minutes. Signed reader links (`?r=` HMAC token) personalise "For your work" with no login. Render is no longer used.
- **Quotas**: each agent has an ordered model list; calls are paced under the per-minute token limit; a spent daily quota stops the run rather than paying.
