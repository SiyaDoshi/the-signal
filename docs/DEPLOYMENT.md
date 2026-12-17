# Free-tier deployment runbook

## 1. Repository and database
GitHub repo: SiyaDoshi/the-signal. User already created a separate Supabase project in Ireland with Data API enabled, automatic grants disabled and automatic RLS enabled. Apply SQL in supabase/migrations/001_initial.sql in the SQL editor (never run against another project). Confirm queries succeeded.

Repository secrets already reported configured: SUPABASE_URL, SUPABASE_SECRET_KEY, GROQ_API_KEY, GEMINI_API_KEY, RESEND_API_KEY. These are not visible to agents and must not be copied into source. The workflow uses the new sb_secret_ API key format. No Supabase personal access token required.

## 2. Verify
Actions -> Verify should run tests and build. Actions -> Generate news edition -> Run workflow, live false for safe preview. After reviewing the RSS source terms, run manually with live true to generate a real draft/public archive edition. Confirm no false claims and quota use in logs and database. If a provider/model is unavailable set the GitHub repository variable GROQ_MODEL (or AI_PROVIDER=gemini and GEMINI_MODEL) to an available free model. No billing.

## 3. Render
Create a **Free** Python web service from the repo, root directory backend, build command pip install -r requirements.txt, start command uvicorn signal_news.api:app --host 0.0.0.0 --port $PORT. Use DEMO_MODE=true until verified. Add SUPABASE_URL and SUPABASE_SECRET_KEY as private environment variables. Set DEMO_MODE=false after live publication approval; API reads from the database. No need to copy AI keys to Render. Check /health.

## 4. Vercel
Import the repo under Hobby (personal/noncommercial). Root directory frontend; framework Next.js. BACKEND_URL is a server-only environment variable pointing at the Render HTTPS URL. Leave it absent if previewing without a backend. Deploy and confirm daily, weekly, archive, story and read-only newsletter preview routes. Production: https://the-signal-teal.vercel.app/.

## 5. Enable automation and newsletters
Daily/weekly website publication is enabled by default following successful live launch tests. To pause scheduled publication, set ENABLE_NEWS_PIPELINE=false as a GitHub repository variable. Manual workflow dispatch remains opt-in for live writes. Scheduled runs: daily 03:17 UTC; weekly Sunday 03:37 UTC. The first scheduled execution has not yet been observed. No always-on Redis, Celery or workers. For subscription delivery, set SUBSCRIPTIONS_OPEN=true in Render only after consent and sender tests. A verified sender/domain is required (test-only sender cannot email arbitrary subscribers). Configure same private random SUBSCRIPTION_SECRET in Render and GitHub, PUBLIC_SITE_URL and NEWSLETTER_FROM in both, RESEND_API_KEY in Render. Review privacy, abuse prevention, sending domain and compliance. Set ENABLE_EMAIL_DELIVERY=true only after testing explicit consent and unsubscribe. No purchase unless user agrees. Resend virtual-recipient launch test passed; a sender domain controlled by the owner remains required for ordinary subscriber delivery. The reading website works independently of email. Email workflow uses a bounded daily batch; monitor provider quota.

## Limitations
Free service cold starts, delayed GitHub scheduling, API quotas and model quality; no guaranteed uptime or fact verification. Render and Vercel reader routes were verified live. The user confirmed the successful SQL migration. Live sending is disabled by default.

### Optional free owner inbox test (before verified domain)
Resend restricts its test sender to the account owner's email. With the owner's agreement, add the email used for Resend as private GitHub Actions repository secret `RESEND_TEST_TO`. Run the separate **Send one owner inbox test** workflow with confirm_send enabled. It uses the existing Resend sending key, reads a published edition, sends exactly one labeled test to that address, and never writes subscriber or delivery rows. No real addresses or provider error bodies are logged. Confirm the email is actually received; this does not open public signup. An owned/verified domain is still necessary to email other subscribers via Resend.
