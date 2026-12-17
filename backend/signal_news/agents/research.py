from ..models import Research
def research(llm, sources, history, feedback):
    return llm.generate("Extract 1–3 modest, concrete claims directly grounded in the current title or excerpt. For a single official company announcement or research abstract, state what its author announced or reports, not that the claim has independent confirmation. Identify missing evidence. Historical context is background only; do not treat it as new evidence. Attribute announcements and allegations. Cite current source IDs for every fact. If only a headline or snippet supports a limited claim, keep the claim narrow and explicitly attributed; do not extrapolate.",
        {"sources":[s.model_dump(mode="json") for s in sources],"history":history,"feedback":feedback}, Research)
