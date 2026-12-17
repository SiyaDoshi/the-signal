from ..models import Draft
def write(llm, facts, choice, feedback):
    return llm.generate("Write a concise independent editorial summary, significance and optional detail. Use only supplied supported or attributed facts. Make implications conditional; disputed claims must be explicitly attributed. Use 1–3 short detail paragraphs for leads, 0–1 for briefs. Include all source IDs used. No copying article prose.",
        {"facts":[f.model_dump() for f in facts],"choice":choice.model_dump(),"feedback":feedback}, Draft)
