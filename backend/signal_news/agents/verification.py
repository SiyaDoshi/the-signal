from ..models import Review
def verify(llm, sources, findings, feedback):
    return llm.generate("Compare each claim with the supplied excerpts. Downgrade claims that are unsupported, disputed or merely reported. Never claim independent corroboration if sources echo an announcement. Do not add details beyond evidence.",
        {"sources":[s.model_dump(mode="json") for s in sources],"research":findings.model_dump(),"feedback":feedback}, Review)
