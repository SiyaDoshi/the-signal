# Deployment

## GitHub Actions
Secrets: `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `RESEND_API_KEY`, `SUBSCRIPTION_SECRET`; optional `SUPABASE_DB_URL`.
Variables: `ENABLE_NEWS_PIPELINE` (default on), `ENABLE_EMAIL_DELIVERY` (keep off until launch), `NEWSLETTER_FROM`, `PUBLIC_SITE_URL`, `SIGNAL_VOICE` (default `af_heart`).
Workflow "Publish The Signal": observe every 4h, daily 00:47 UTC, weekly Sunday 01:37 UTC; manual runs can choose the job, force a rebuild and toggle the evaluation.
Note: GitHub pauses scheduled workflows in a repo with no commits for 60 days. Re-enable from the Actions tab if that happens.

## Vercel
Root directory `frontend`. Build command `npm run build` (applies migrations, then builds).
Environment: `SUPABASE_URL` + `SUPABASE_SECRET_KEY` (or the integration's `NEXT_PUBLIC_SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` + `POSTGRES_URL_NON_POOLING`); `SUBSCRIPTION_SECRET` (same as GitHub) for signup tokens; `GROQ_API_KEY` to enable "Ask about this story"; `SUBSCRIPTIONS_OPEN=true` + `RESEND_API_KEY` + `NEWSLETTER_FROM` only at launch. Without Supabase variables the site falls back to `BACKEND_URL` (old Render API) or a labelled design preview.

## Launch checklist (not done yet)
- Verified sending domain in Resend; `NEWSLETTER_FROM` on that domain.
- Test confirm, preferences, one-click unsubscribe end to end with a real inbox.
- Then set `SUBSCRIPTIONS_OPEN=true` (Vercel) and `ENABLE_EMAIL_DELIVERY=true` (GitHub). Waitlisted sign-ups get a confirmation email before receiving anything.
