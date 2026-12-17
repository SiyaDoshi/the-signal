# Data and storage

Run supabase/migrations/001_initial.sql on the new project. It enables pgvector and RLS; all public-schema tables are inaccessible to anon/authenticated roles unless explicitly changed. The server secret key bypasses RLS and must stay on trusted servers.

| Table | Contents |
|---|---|
| stories | Approved summaries, detail, fact-level source IDs, source links/title/publisher/date, score, category, optional 384D embedding |
| editions | Unique dated daily/weekly editions; ordered story IDs instead of duplicated article text |
| subscribers | Email, frequency, categories, confirmation state, hashed token |
| deliveries | Edition/email key and sent time; prevents repeated newsletter delivery |
| seen_sources | SHA256-derived source identifiers; expire after 45 days |

Raw article excerpts live only in memory during the batch. No permanent RSS dumps, model prompts, full original articles, or images. Metadata is small, but actual database size (including indexes and vector data) must be monitored; do not claim an exact capacity. Initially retain approved story history and editions, and prune seen-source IDs during live runs. Future retention rules should preserve edition references and consent records. Do not delete user data without explicit retention rules.
