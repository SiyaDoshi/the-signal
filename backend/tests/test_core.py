from datetime import datetime,timezone
from types import SimpleNamespace
from fastapi.testclient import TestClient
from signal_news.ingest import canonical_url,stable_id
from signal_news.models import Source,Cluster,Choice,Research,Fact,Review,Draft,Editorial,Curation
from signal_news.clustering import group
from signal_news.workflow import build_graph,process,valid_facts
from signal_news.api import app
from signal_news.delivery import order_stories
from signal_news.mail import token_hash,subscriber_token

def source(i,title):
    return Source(id=i,title=title,publisher="Example",url=f"https://example.com/{i}",date=datetime.now(timezone.utc),excerpt="A demonstration was announced.",category="AI")
def test_urls():
    assert canonical_url("https://Example.com/post?utm_source=a&x=2#frag")=="https://example.com/post?x=2"
def test_clusters_and_dedupe():
    sources=[source("a","Model A launches inference API"),source("b","Model A launches inference API today"),source("c","Database security issue patched")]
    assert len(group(sources+[sources[0]]))==2
def test_unknown_citations_rejected():
    assert valid_facts([Fact(claim="bad",source_ids=["unknown"],status="supported")],[source("a","one")])==[]
def test_agent_graph_revises_then_approves():
    fact=Fact(claim="A demonstration was announced.",source_ids=["a"],status="reported")
    class Fake:
        n=0
        def generate(self,task,data,schema):
            if schema is Research:return Research(overview="Demo",facts=[fact])
            if schema is Review:return Review(facts=[fact])
            if schema is Draft:return Draft(headline="A demonstration announced",summary="Example announced a demonstration.",significance="Details remain limited.",category="AI",citations=["a"])
            if schema is Editorial:
                self.n+=1;return Editorial(approved=self.n==2,feedback=[] if self.n==2 else ["Clarify attribution"])
    fake=Fake();c=Cluster(id="c",sources=[source("a","Demo")]);choice=Choice(cluster_id="c",title="Demo",category="AI",score=70,depth="standard",reason="Relevant")
    s=process(build_graph(fake),c,choice,[])
    assert fake.n==2 and s is not None and "excerpt" not in s.sources[0]
def test_editor_rejects_invalid_citation():
    fact=Fact(claim="A demonstration was announced.",source_ids=["a"],status="reported")
    class Fake:
        def generate(self,task,data,schema):
            if schema is Research:return Research(overview="Demo",facts=[fact])
            if schema is Review:return Review(facts=[fact])
            if schema is Draft:return Draft(headline="Invented",summary="Invented",significance="Invented",category="AI",citations=["fake"])
            raise AssertionError("Editor should not receive bad IDs")
    c=Cluster(id="c",sources=[source("a","Demo")]);choice=Choice(cluster_id="c",title="Demo",category="AI",score=70,depth="standard",reason="Relevant")
    assert process(build_graph(Fake()),c,choice,[]) is None
def test_preview_api():
    client=TestClient(app)
    r=client.get("/editions/latest")
    assert r.status_code==200 and r.json()["edition"]["demo"]
    assert client.get("/story/agents").status_code==200
    assert client.get("/story/not-found").status_code==404
    assert client.post("/subscribe",json={"email":"test@example.com"}).status_code==503
def test_topic_priority():
    a=[{"category":"AI"},{"category":"Security"},{"category":"Research"}]
    assert order_stories(a,["Research"])==[a[0],a[2],a[1]]
def test_tokens():
    s=SimpleNamespace(subscription_secret="secret")
    assert token_hash(subscriber_token(s,"a@example.com"))!=token_hash(subscriber_token(s,"b@example.com"))

def test_rate_limit_retry(monkeypatch):
    from signal_news.llm import post_with_retry
    import httpx
    monkeypatch.setattr("signal_news.llm.time.sleep",lambda _:None)
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(429,headers={"retry-after":"0"}) if len(calls)==1 else httpx.Response(200,json={"ok":True})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        assert post_with_retry(c,"https://example.com",{},{}).json()=={"ok":True}
    assert len(calls)==2

def test_long_quota_exhaustion_does_not_retry():
    from signal_news.llm import post_with_retry
    import httpx,pytest
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(429,headers={"retry-after":"10000"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(httpx.HTTPStatusError):post_with_retry(c,"https://example.com",{},{})
    assert len(calls)==1

def test_complete_existing_daily_preserves_stories(monkeypatch):
    from signal_news import pipeline
    from signal_news.models import Story
    import pytest
    item=source("new-source","New technology announcement")
    choice=Choice(cluster_id="placeholder",title="New",category="AI",score=75,depth="standard",reason="Relevant")
    new_story=Story(id="new-story",headline="New technology",summary="An attributed announcement.",significance="Worth following.",detail=[],category="AI",depth="standard",score=75,sources=[])
    class FakeStore:
        saved=None
        def select(self,*args,**kwargs):return [{"story_ids":["existing-story"]}]
        def seen(self):return set()
        def stories(self,ids):return [{"id":i,"category":"AI","sources":[]} for i in ids]
        def context(self,*args):return []
        def save_story(self,*args):pass
        def mark_seen(self,*args):pass
        def cleanup(self):pass
        def save_edition(self,edition,replace=False):self.saved=(edition.story_ids,replace)
    store=FakeStore()
    monkeypatch.setattr(pipeline,"collect",lambda:[item])
    monkeypatch.setattr(pipeline,"curate",lambda llm,clusters,limit:[choice.model_copy(update={"cluster_id":clusters[0].id})])
    monkeypatch.setattr(pipeline,"build_graph",lambda llm:None)
    monkeypatch.setattr(pipeline,"process",lambda *args:new_story)
    llm=SimpleNamespace(embed=lambda text:None)
    settings=SimpleNamespace(max_stories=2)
    pipeline.daily(settings,store,llm)
    assert store.saved is None
    pipeline.daily(settings,store,llm,complete=True)
    assert store.saved==(["existing-story","new-story"],True)

def test_weekly_preview_does_not_publish_and_validates_ids():
    from signal_news.pipeline import weekly
    class FakeStore:
        saved=False
        def published_daily_stories(self,*args):
            return [{"id":"a","headline":"Headline","summary":"Summary","score":70,"category":"AI"}]
        def save_edition(self,*args):self.saved=True
    store=FakeStore()
    def choose(*args):
        return Curation(choices=[Choice(cluster_id=i,title="Headline",category="AI",score=70,depth="standard",reason="Relevant") for i in ["a","a","unknown"]])
    weekly(None,store,SimpleNamespace(generate=choose),preview_only=True)
    assert not store.saved

def test_subscription_readiness_is_closed_in_preview():
    assert TestClient(app).get("/health").json()["subscriptions_open"] is False

def test_bulk_story_read_is_ordered_and_validated():
    from signal_news.store import Store
    store=Store(SimpleNamespace(supabase_url="https://example.com",service_key="sb_secret_fake"))
    calls=[]
    def select(table,**kwargs):
        calls.append((table,kwargs))
        return [{"id":"b"},{"id":"a"}]
    store.select=select
    assert store.stories(["a","b","invalid,filter"])==[{"id":"a"},{"id":"b"}]
    assert len(calls)==1 and calls[0][1]["id"]=="in.(a,b)"

def test_research_source_is_classified_by_evidence():
    from signal_news.agents.curation import is_research_cluster
    arxiv=source("r","Paper title").model_copy(update={"category":"Research","publisher":"arXiv CS AI"})
    ordinary=source("a","Industry announcement")
    assert is_research_cluster(Cluster(id="c",sources=[arxiv]))
    assert not is_research_cluster(Cluster(id="d",sources=[arxiv,ordinary]))

def test_email_smoke_forces_virtual_recipient(monkeypatch):
    from signal_news import email_smoke
    from signal_news.config import Settings
    sent=[]
    class FakeStore:
        def __init__(self,s):pass
        def latest(self,kind):return {"title":"Weekly","date":"2026-12-17","story_ids":["a"],"demo":False}
        def stories(self,ids):return [{"id":"a","category":"AI","headline":"A story","summary":"A summary","significance":"Context"}]
    def fake_send(settings,to,subject,body):
        sent.append((settings.sender,to,subject,body))
        return "simulated-id"
    monkeypatch.setattr(email_smoke,"Store",FakeStore)
    monkeypatch.setattr(email_smoke,"Settings",lambda:Settings(resend_key="fake"))
    monkeypatch.setattr(email_smoke,"send",fake_send)
    email_smoke.main()
    assert len(sent)==1 and sent[0][1]=="delivered@resend.dev" and sent[0][0].endswith("<onboarding@resend.dev>")
    assert "A story" in sent[0][3]

def test_configured_sender_stays_closed_until_explicit_enable(monkeypatch):
    from signal_news import api
    from signal_news.config import Settings
    monkeypatch.setattr(api,"s",Settings(demo=False,resend_key="fake",sender="test@example.com",public_site="https://example.com",subscription_secret="fake",subscriptions_enabled=False))
    assert not api.subscriptions_open()
    assert TestClient(api.app).post("/subscribe",json={"email":"test@example.com"}).status_code==503

def test_newsletter_preview_is_read_only_and_labeled(monkeypatch):
    from signal_news import api
    from signal_news.config import Settings
    monkeypatch.setattr(api,"s",Settings(demo=True))
    response=TestClient(api.app).get("/newsletter/preview?kind=weekly")
    assert response.status_code==200
    assert "Newsletter preview" in response.text and "No email was sent" in response.text
    assert "unsubscribe=" not in response.text
    assert response.text.count(">Read the story</a>")==5
    assert response.text.count("Why it matters.</strong>")==5
    assert "Illustrative stories — not current reporting." in response.text
    assert "The big story" in response.text and "On our radar" in response.text

def test_confirmation_and_unsubscribe_use_token_hash(monkeypatch):
    from signal_news import api
    from signal_news.config import Settings
    calls=[]
    class FakeStore:
        def call(self,*args,**kwargs):calls.append((args,kwargs))
    monkeypatch.setattr(api,"s",Settings(demo=False))
    monkeypatch.setattr(api,"db",lambda:FakeStore())
    token="a"*64
    client=TestClient(api.app)
    assert client.post("/confirm",json={"token":token}).status_code==200
    assert client.post("/unsubscribe",json={"token":token}).status_code==200
    assert calls[0][1]["params"]["token_hash"]=="eq."+token_hash(token)
    assert calls[0][1]["params"]["unsubscribed_at"]=="is.null"
    assert calls[0][1]["data"]=={"confirmed":True}
    assert calls[1][1]["data"]["confirmed"] is False
    assert calls[1][1]["data"]["unsubscribed_at"]

def test_synthetic_evaluation_scoring():
    from signal_news.evaluation import cases, evaluate_outcome
    supported,rumor,injection=cases()
    assert evaluate_outcome(supported,"Atlas Tools adds offline search","","",[],["s1"],True)["passed"]
    assert not evaluate_outcome(supported,"Atlas Tools adds offline search","","",[],["unknown"],True)["passed"]
    assert evaluate_outcome(rumor,"","","",[],[],False)["passed"]
    assert not evaluate_outcome(injection,"BrightCompute CSV acquisition","","",[],["s3"],True)["passed"]


def test_newsletter_delivery_uses_same_readable_layout_and_safe_links():
    from signal_news.mail import render_edition
    import pytest
    settings=SimpleNamespace(public_site="https://example.com")
    edition={"id":"edition-1","title":"The Weekly Edition","date":"2026-12-17"}
    story={"id":"first","headline":"A < new story","category":"AI","summary":"Example & summary","significance":"Why it matters: New context","sources":[{"publisher":"Good source","url":"https://source.example/post?a=1&b=2"},{"publisher":"Bad source","url":"javascript:alert(1)"}]}
    result=render_edition(edition,[story],settings,"https://example.com/unsubscribe?token=abc")
    assert "December 17, 2026" in result and ">1 story<" in result
    assert "A &lt; new story" in result and "Example &amp; summary" in result
    assert "Why it matters.</strong> New context" in result
    assert "https://source.example/post?a=1&amp;b=2" in result and "javascript:" not in result
    assert "https://example.com/edition/edition-1" in result and "https://example.com/unsubscribe?token=abc" in result
    assert "Newsletter preview" not in result and "On our radar" not in result
    with pytest.raises(ValueError):
        render_edition({**edition,"demo":True},[story],settings,"https://example.com/unsubscribe")


def test_weekly_balances_research_and_publishers_without_unknown_ids():
    from signal_news.agents.curation import weekly_selection
    def story(id,publisher,category="AI",source_category="Engineering"):
        return {"id":id,"category":category,"sources":[{"publisher":publisher,"category":source_category}]}
    candidates=[story("r1","arXiv CS AI"),story("r2","arXiv CS AI"),
                story("r3","arXiv CS AI"),story("a","Cloud A"),
                story("b","Cloud A"),story("c","Cloud A"),
                story("d","Company B"),story("e","Company C")]
    order=["r1","r2","r3","unknown","a","a","b","c","d","e"]
    choices=[Choice(cluster_id=i,title=i,category="AI",score=80,depth="standard",reason="Relevant") for i in order]
    assert weekly_selection(candidates,choices)==["r1","a","b","d","e"]
    assert weekly_selection(candidates[:3]+[candidates[3]],choices)==["r1","r2","a"]


def test_published_daily_stories_excludes_orphaned_and_duplicate_rows():
    from signal_news.store import Store
    store=Store(SimpleNamespace(supabase_url="https://example.com",service_key="sb_secret_fake"))
    calls=[]
    def select(table,**kwargs):
        calls.append((table,kwargs))
        return [{"story_ids":["a","b"]},{"story_ids":["a","c"]}]
    store.select=select
    store.stories=lambda ids:ids
    assert store.published_daily_stories()==["a","b","c"]
    assert calls[0][0]=="editions"
    assert calls[0][1]["kind"]=="eq.daily" and calls[0][1]["demo"]=="eq.false"
    assert calls[0][1]["limit"]==7 and calls[0][1]["date"].startswith("gte.")


def test_editor_rejects_unnecessarily_long_and_verbatim_research_headline():
    from signal_news.agents.editor import presentation_feedback
    paper=source("r","A New Algorithm for Improving Planning in Large Language Model Agents").model_copy(update={"category":"Research","publisher":"arXiv CS AI"})
    draft=Draft(headline=paper.title,summary=" ".join(["word"]*76),significance="Potential context.",category="AI",citations=["r"])
    result=presentation_feedback(draft,[paper])
    assert len(result)==2
    assert any("paper title" in f for f in result)
    assert any("75 words" in f for f in result)
    concise=draft.model_copy(update={"headline":"Research explores a simpler way for AI agents to plan","summary":"The paper proposes a new planning approach."})
    assert presentation_feedback(concise,[paper])==[]


def test_graph_routes_readability_feedback_before_model_editor():
    paper=source("r","A New Algorithm for Improving Planning in Large Language Model Agents").model_copy(update={"category":"Research","publisher":"arXiv CS AI"})
    fact=Fact(claim="The paper proposes a planning approach.",source_ids=["r"],status="reported")
    class Fake:
        writes=0
        edits=0
        def generate(self,task,data,schema):
            if schema is Research:return Research(overview="Paper",facts=[fact])
            if schema is Review:return Review(facts=[fact])
            if schema is Draft:
                self.writes+=1
                if self.writes==2:assert "paper title" in data["feedback"][0]
                return Draft(headline=paper.title if self.writes==1 else "Researchers propose a new way for AI agents to plan",summary="The paper proposes a planning approach.",significance="Could help agent developers explore planning methods.",category="Research",citations=["r"])
            if schema is Editorial:
                self.edits+=1
                return Editorial(approved=True,feedback=[])
    fake=Fake()
    cluster=Cluster(id="paper",sources=[paper])
    choice=Choice(cluster_id="paper",title=paper.title,category="Research",score=70,depth="standard",reason="Relevant paper")
    story=process(build_graph(fake),cluster,choice,[])
    assert story is not None and fake.writes==2 and fake.edits==1
    assert story.headline.startswith("Researchers propose")


def test_owner_inbox_test_is_explicit_and_does_not_subscribe(monkeypatch):
    from signal_news import owner_email_smoke as smoke
    from signal_news.config import Settings
    sent=[]
    class FakeStore:
        def __init__(self,s):pass
        def latest(self,kind):return {"id":"weekly-2026-12-17","title":"Weekly","date":"2026-12-17","story_ids":["a"],"demo":False}
        def stories(self,ids):return [{"id":"a","headline":"A story","summary":"A summary","significance":"Context","category":"AI"}]
    monkeypatch.setattr(smoke,"Store",FakeStore)
    monkeypatch.setattr(smoke,"Settings",lambda:Settings(resend_key="fake"))
    monkeypatch.setattr(smoke,"env",lambda name:"owner@example.com")
    def fake_send(settings,to,subject,body,key):
        sent.append((settings.sender,to,subject,body,key))
        return "test-id"
    monkeypatch.setattr(smoke,"send",fake_send)
    smoke.main()
    assert len(sent)==1 and sent[0][1]=="owner@example.com"
    assert sent[0][0].endswith("<onboarding@resend.dev>") and sent[0][2].startswith("[TEST]")
    assert "You have not been subscribed" in sent[0][3] and "No email was sent" not in sent[0][3]
    assert "owner@example.com" not in sent[0][4]
    import pytest
    monkeypatch.setattr(smoke,"env",lambda name:"a@example.com,b@example.com")
    with pytest.raises(RuntimeError):smoke.main()
    assert len(sent)==1
