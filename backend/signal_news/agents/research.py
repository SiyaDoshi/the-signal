from ..models import Research
def research(llm, sources, history, feedback):
    return llm.generate("Extract factual claims and identify missing evidence. Historical context is background only; do not treat it as new evidence. Attribute announcements and allegations. Cite current source IDs for every fact. If only a headline or snippet supports a limited claim, do not extrapolate.",
        {"sources":[s.model_dump(mode="json") for s in sources],"history":history,"feedback":feedback}, Research)
