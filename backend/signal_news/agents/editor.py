from ..models import Editorial
def edit(llm, draft, facts, feedback):
    return llm.generate("Reject any factual assertion not backed by supplied facts, lack of attribution, sensationalism, or excessive repetition. Check headline, body and significance. Return approval only if publication is supported; otherwise actionable corrections.",
        {"draft":draft.model_dump(),"facts":[f.model_dump() for f in facts],"previous_feedback":feedback}, Editorial)
