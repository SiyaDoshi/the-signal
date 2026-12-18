# Decisions

The living product decision record is kept in the project's Claude workspace. Technical decisions reflected in this repository:

- Dec 18, 2026: global audience; edition = day line, essentials, For your work (by interests), Also noticed; weekly adds trend of the week and career signal.
- Dec 18, 2026: story = what happened, why it matters (one general explanation), who it affects (optional, shown to all), trust label, sources with the primary source first.
- Dec 18, 2026: five agents on LangGraph (Scout, Editor-in-chief, Reporter, Fact-checker on a different model family, Producer); LangChain not used.
- Dec 18, 2026: full articles read transiently for writing and checking; never stored; robots.txt respected; paywalled sources not fetched.
- Dec 18, 2026: Render removed; Next.js reads Supabase server-side; migrations applied in the Vercel build.
- Dec 18, 2026: audio by Kokoro (Apache 2.0) in GitHub Actions; no Google Cloud billing.
- Dec 18, 2026: real-day single-model comparison replaces the synthetic evaluation.
- Dec 18, 2026: public sends stay off until a verified domain and consent flow are tested; sign-ups are waitlisted until then.
