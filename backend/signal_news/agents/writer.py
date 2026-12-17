from ..models import Draft

def write(llm, facts, choice, feedback, sources=()):
    return llm.generate(
        "Write for a busy technology reader or working software engineer, not a specialist researcher. "
        "Headline: lead with what actually changed, ideally 8–14 words; never copy a long academic paper title. "
        "Summary: one or two short sentences, normally 25–55 words. State who did what and the concrete outcome. "
        "Significance: normally 15–35 words; say who might benefit or what could change, without generic hype. "
        "Use everyday verbs, natural sentences, and plain English. Prefer the function to unexplained acronyms or method names. "
        "Retain meaningful company and product names, important figures and qualifications; explain uncommon terms in context. "
        "Use only supplied supported or attributed facts. Attribute first-party claims and preprint findings, including in the headline when necessary. "
        "Do not turn a reported or proposed result into a confirmed result. Frame implications as conditional. "
        "If evidence is sparse, write a short attributed update; never pad it. Use up to three short detail paragraphs for leads and at most one for briefs. "
        "Include all source IDs used. No copying article prose, invented definitions or additional claims.",
        {"facts":[f.model_dump() for f in facts],"choice":choice.model_dump(),
         "source_metadata":[{"id":s.id,"publisher":s.publisher,"title":s.title,"category":s.category} for s in sources],
         "feedback":feedback}, Draft)
