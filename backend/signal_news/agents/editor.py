import re
from ..models import Editorial

def words(value):
    return re.findall(r"\w+(?:[-’']\w+)*", value, flags=re.UNICODE)

def presentation_feedback(draft, sources):
    """Deterministic size/readability checks, separate from factual model review."""
    feedback=[]
    for label, value, maximum in (
        ("Headline",draft.headline,18),("Summary",draft.summary,75),("Significance",draft.significance,48),
    ):
        if not words(value):
            feedback.append(f"{label} is empty; write a concise supported statement")
        elif len(words(value))>maximum:
            feedback.append(f"{label} exceeds {maximum} words; shorten without losing attribution or caveats")
    if sources and all(s.category=="Research" or s.publisher.lower().startswith("arxiv") for s in sources):
        normalized=[w.casefold() for w in words(draft.headline)]
        if len(normalized)>=9 and any(normalized==[w.casefold() for w in words(s.title)] for s in sources):
            feedback.append("The headline repeats a long paper title; describe the research finding in plain English")
    return feedback

def edit(llm, draft, facts, feedback):
    return llm.generate(
        "Check every factual assertion against supplied facts. Reject missing attribution, overstatement, invented details, sensationalism or repetition. "
        "Also read as a busy tech-industry newsletter subscriber: the headline and summary should quickly communicate what happened, and significance should explain a specific practical implication. "
        "Reject needless specialist jargon, long paper titles, unexplained acronyms and generic filler such as 'a step toward a more efficient future' when a concrete supported alternative is available. "
        "Keep useful product names, figures, uncertainty and qualifications; do not simplify away evidence. "
        "A narrowly attributed report of an official announcement or research finding may be publishable with a single original source. "
        "Conditional editorial significance is acceptable when clearly distinguished from fact. "
        "Return approval only if both evidence and clarity are adequate; otherwise give precise actionable corrections, without introducing facts.",
        {"draft":draft.model_dump(),"facts":[f.model_dump() for f in facts],"previous_feedback":feedback}, Editorial)
