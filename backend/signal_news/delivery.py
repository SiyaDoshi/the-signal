"""Separate send job; never runs unless explicitly enabled. Resend idempotency + delivery ledger."""
import argparse
from datetime import datetime, timezone
from .config import Settings,env
from .store import Store
from .mail import render_edition,send,subscriber_token
from .ingest import stable_id

def order_stories(stories,topics):
    # Preserve lead story for broad industry coverage, prioritize preferences after it.
    if not topics or not stories:return stories
    return [stories[0]]+sorted(stories[1:],key=lambda x:x["category"] not in topics)

def deliver(kind):
    s=Settings()
    if not(s.public_site and s.sender and s.resend_key and s.subscription_secret):
        raise RuntimeError("Email delivery is not configured")
    store=Store(s)
    edition=store.latest(kind)
    if not edition:return
    if edition["date"]!=datetime.now(timezone.utc).date().isoformat():
        print("No fresh edition; skipping delivery");return
    stories=store.stories(edition["story_ids"])
    limit=min(90,int(env("DAILY_SEND_LIMIT","50")))
    rows=store.select("subscribers",frequency="eq."+kind,confirmed="eq.true",unsubscribed_at="is.null",order="email.asc",limit=limit)
    for row in rows:
        email=row["email"]
        if store.select("deliveries",edition_id="eq."+edition["id"],subscriber_email="eq."+email,limit=1):continue
        unsubscribe=s.public_site+"/subscribe?unsubscribe="+subscriber_token(s,email)
        content=render_edition(edition,order_stories(stories,row["topics"]),s,unsubscribe)
        try:
            send(s,email,"The Signal — "+edition["title"],content,stable_id(edition["id"]+":"+email))
            store.upsert("deliveries",{"edition_id":edition["id"],"subscriber_email":email},"edition_id,subscriber_email",ignore=True)
        except Exception as exc:print("Delivery failed:",type(exc).__name__)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--kind",choices=["daily","weekly"],required=True);a=p.parse_args();deliver(a.kind)
