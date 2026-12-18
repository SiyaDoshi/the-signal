"""Editor-in-chief: judges the whole edition at once.

It is the only role that sees every shortlisted event together, so it decides what is
essential for everyone, what belongs in the interest-based section, what is a one-line
mention, and what to skip. Story count follows the news, not a quota.
"""
from ..models import EditionPass, EditorPlan, WeeklyPlan

DAILY_TASK = """Plan today's edition of The Signal, a global newsletter for people who work in technology:
engineers, AI professionals, students, product and business people.

Decide for every event:
- "essential": news everyone in tech should know today. Major launches and models, big-company strategy, large
  funding or acquisitions, layoffs, major outages or breaches, regulation and court rulings, chips and infrastructure
  shifts. Usually 2-5; up to {max_essentials} only on a very big day; 1-2 on a quiet day.
- "work": meaningful for readers with a specific interest (developer tools, cloud, security, open source, research,
  startups...), but not for everyone. Up to {max_for_work}.
- "noticed": worth one line, not a full story. Up to 5.
- "skip": routine releases, promotions, opinion, how-tos, rumours with one weak source, or duplicates of another event.

Weigh: independent coverage, momentum, breadth of impact, practical consequence (changes what people build, buy,
learn or how they work), source credibility, and novelty. A higher score means more outside attention, but you decide.
Avoid two picks about the same event. If an event continues an earlier story (see "previously"), pick it only if
something materially new happened. Give a short concrete reason for each decision. Use only the given ids."""

PASS_TASK = """You are doing the final pass on today's edition. Write day_line: one calm sentence (max 30 words) that
captures the day for a busy reader, naming the biggest development. Return the essential story ids in order of
importance. List in drop any story that duplicates another one in the edition."""

WEEKLY_TASK = """Plan the weekly edition of The Signal from this week's published stories.
- story_ids: the 4-7 developments that mattered most this week, most important first.
- day_line: one sentence summing up the week.
- trend_title and trend (80-130 words): the one pattern that connects several of this week's stories and what it
  means. Only claim what the stories support; cite them via trend_story_ids.
- career_signal (60-110 words): what this week means for people's work and careers in tech: skills gaining value,
  hiring or layoffs, tools worth learning. Grounded in the stories, practical, no hype, no generic advice."""


def plan(llm, clusters, settings):
    data = {"events": [{
        "id": c.id, "headline": c.title, "score": c.score,
        "outlets": c.signals.get("outlet_names", [])[:6], "techmeme": c.signals.get("techmeme"),
        "hn_points": c.signals.get("hn_points"), "first_party": c.signals.get("primary"),
        "tags": c.tags, "excerpt": next((s.excerpt[:200] for s in c.sources if s.excerpt), ""),
        "previously": [p["headline"] for p in c.previous[:2]],
    } for c in clusters]}
    task = DAILY_TASK.format(max_essentials=settings.max_essentials, max_for_work=settings.max_for_work)
    return llm.generate("editor", task, data, EditorPlan, max_tokens=3000)


def final_pass(llm, stories):
    data = {"stories": [{"id": s.id, "headline": s.headline, "what_happened": s.summary} for s in stories]}
    return llm.generate("editor", PASS_TASK, data, EditionPass, max_tokens=900)


def weekly(llm, stories):
    data = {"stories": [{"id": s["id"], "headline": s["headline"], "what_happened": s["summary"],
                         "why_it_matters": s["significance"], "category": s["category"],
                         "outlets": (s.get("trust") or {}).get("outlets", 0)} for s in stories]}
    return llm.generate("editor", WEEKLY_TASK, data, WeeklyPlan, max_tokens=2200)
