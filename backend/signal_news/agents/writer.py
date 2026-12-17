from ..models import Draft
def write(llm, facts, choice, feedback):
    return llm.generate("Write an understated concise editorial summary, significance and optional detail. If evidence is sparse, write a brief attributed update even for a lead choice: do not stretch it to fill space. Use only supplied supported or attributed facts. Frame significance as a limited implication or as why the announcement is worth following, not a new factual assertion. Make implications conditional; disputed claims must be explicitly attributed. Use 1–3 short detail paragraphs for leads, 0–1 for briefs. Include all source IDs used. No copying article prose.",
        {"facts":[f.model_dump() for f in facts],"choice":choice.model_dump(),"feedback":feedback}, Draft)
