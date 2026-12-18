# Database

Migrations live in `supabase/migrations/` and are applied automatically by `frontend/scripts/migrate.mjs` during the Vercel build (using the Postgres URL from the Vercel–Supabase integration or `SUPABASE_DB_URL`), or by the "Apply database migrations" workflow. Applied versions are recorded in `schema_migrations`. The pipeline and website keep working on the old columns if a migration hasn't run yet.

| Table | Contents | Retention |
|---|---|---|
| stories | headline, summary (what happened), significance (why it matters), detail (background), who_affects, trust, interests, event_id, cited claims, source links, 384-d embedding | kept (archive) |
| editions | kind, date, ordered story_ids, sections (essentials, work, noticed, trend, audio, audio_script), day_line, career_signal, log (run log + evaluation) | kept |
| subscribers | email, role, field, interests, frequency (daily/weekly/both), confirmed, waitlist, token_hash | until unsubscribe |
| deliveries | edition + email, prevents double sends | kept |
| seen_sources | hashes of articles already used in a story | 45 days |
| observed_items | first-seen time per article (momentum) | 4 days |
| feedback | edition, hashed voter, useful yes/no | kept |
| ask_usage | daily count of story questions (cap 300/day) | small |

Never stored: article text, raw feeds, images, prompts. Storage bucket `public-assets`: `audio/<edition>.mp3` (pruned after 30 days) and `email/<kind>-latest.html`.
