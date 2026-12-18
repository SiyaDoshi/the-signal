"""Reporter: turns an event into a story.

It reads the full articles (held in memory only), combines facts from every source,
and writes the story in The Signal's structure. Each factual statement is listed as a
claim with the source IDs that support it, so the Fact-checker and code can verify it.
"""
from ..models import Draft
from ..sources import INTERESTS

TASK = """Write one story for The Signal. Readers are engineers, AI professionals, students, and product and business
people. Combine facts from all sources; never copy their sentences.

Structure:
- headline: 8-14 words, says what actually changed. Attribute claims that aren't confirmed ("X says...").
- what_happened: 2-3 short sentences, 35-70 words. Who did what, when, with the key numbers.
- why_it_matters: 1-2 sentences, 20-45 words, one general explanation for every reader. Concrete, no hype,
  no filler such as "a step toward the future". Clearly mark interpretation as interpretation ("could", "likely").
- who_it_affects: 0-3 entries, ONLY when the impact differs meaningfully by group (e.g. developers, students,
  investors, employees, regulators, users). Each effect one sentence. Leave empty when it adds nothing.
- background: 0-2 short paragraphs (max 60 words each) with the context a student would need. If "previously"
  is given, say briefly what changed since the earlier coverage.
- claims: every factual statement in what_happened and background as a short claim, each with the IDs of the
  sources that state it. Interpretation in why_it_matters is not a claim.
- category, and up to 3 interests from: """ + ", ".join(INTERESTS) + """.

Rules: use only facts in the sources. Prefer the first-party source for what a company announced and
independent outlets for everything else. Keep uncertainty ("reportedly", "according to"). If feedback from the
fact-checker is given, fix exactly those problems."""


def report(llm, sources, texts, previous, feedback):
    data = {
        "sources": [{"id": s.id, "publisher": s.publisher, "type": s.kind, "title": s.title,
                     "published": s.date.date().isoformat(),
                     "text": texts.get(s.id) or s.excerpt} for s in sources],
        "previously": [{"date": p.get("published_at", "")[:10], "headline": p["headline"], "what_happened": p["summary"]}
                       for p in previous[:3]],
        "feedback": feedback,
    }
    return llm.generate("reporter", TASK, data, Draft, max_tokens=1800)
