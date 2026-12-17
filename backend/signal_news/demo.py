"""Clearly labeled fictional content. Never sent to subscribers or stored as live news."""
from .models import Story, Edition

def preview():
    samples=[
        ("agents","AI","Beyond the chatbot","Agent systems are moving from single responses to coordinated tasks. A fictional case study explores how a research agent and an editorial agent can work together.","Why it matters: reliable handoffs and evidence checks matter more than the number of agents.",["A useful system assigns distinct responsibilities and provides a clear way to reject unsupported output.","The important engineering question is whether collaboration improves quality enough to justify extra model calls."],"lead"),
        ("open-source","Engineering","Better tools, less friction","In this illustrative story, an open-source tool makes it easier for teams to test and ship applications.","Small improvements to developer workflows can add up over time.",["A real article would include documented changes, limitations and original release notes."],"standard"),
        ("chips","Big Tech","Computing at a turning point","A sample industry briefing looks at the relationship between AI infrastructure and the cost of deploying models.","Infrastructure choices affect both startups and established companies.",["Real coverage would distinguish confirmed announcements from forecasts and commentary."],"standard"),
        ("research","Research","Making AI evaluation more useful","A fictional research update explores how evaluation can capture failures that conventional benchmarks miss.","Better evaluation makes AI systems easier to trust and improve.",[],"brief"),
        ("security","Security","Security becomes part of the workflow","An illustrative update describes how security reviews can be integrated earlier into software development.","Early detection can reduce avoidable rework.",[],"brief"),
    ]
    stories=[Story(id=i,headline=h,summary=s,significance=w,detail=d,category=c,depth=depth,score=90-j*5,sources=[],demo=True) for j,(i,c,h,s,w,d,depth) in enumerate(samples)]
    edition=Edition(id="preview-daily",kind="daily",date="2026-12-16",title="The Daily Edition",story_ids=[s.id for s in stories],demo=True)
    return edition,stories
