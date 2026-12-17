from ..models import Review
def verify(llm, sources, findings, feedback):
    return llm.generate("Compare each claim with the supplied source titles and excerpts. The status reported is appropriate for a directly supported, explicitly attributed statement about what an official source announced or what a paper reports, even when only one original source is available. Correct overly strong claims into narrow attributed claims when the source supports them. Downgrade claims that are unsupported, disputed or merely reported. Never claim independent corroboration if sources echo an announcement. Preserve source IDs exactly. Do not add details beyond evidence.",
        {"sources":[s.model_dump(mode="json") for s in sources],"research":findings.model_dump(),"feedback":feedback}, Review)
