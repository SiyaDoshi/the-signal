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
