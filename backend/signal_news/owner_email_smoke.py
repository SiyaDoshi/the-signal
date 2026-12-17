"""Explicit one-recipient inbox test; no subscription or delivery ledger changes."""
import re
from dataclasses import replace
from .config import Settings, env
from .store import Store
from .mail import render_edition, send
from .email_smoke import TEST_SENDER
from .ingest import stable_id

def main():
    settings=Settings()
    recipient=env("RESEND_TEST_TO")
    if not settings.resend_key or not recipient:
        raise RuntimeError("Configure RESEND_API_KEY and RESEND_TEST_TO as private repository secrets")
    if not re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+",recipient) or len(recipient)>254:
        raise RuntimeError("RESEND_TEST_TO must be one email address")
    store=Store(settings)
    edition=store.latest("weekly") or store.latest("daily")
    if not edition or edition.get("demo"):
        raise RuntimeError("A real edition is required")
    stories=store.stories(edition["story_ids"])
    if not stories or any(story.get("demo") for story in stories):
        raise RuntimeError("No genuine stories to test")
    settings=replace(settings,sender=TEST_SENDER,public_site="https://the-signal-teal.vercel.app")
    body=render_edition(edition,stories,settings,"",test_delivery=True)
    key="owner-newsletter-"+stable_id(edition["id"]+":"+recipient)
    try:
        ident=send(settings,recipient,"[TEST] The Signal — "+edition["title"],body,key)
    except Exception as exc:
        # Never put the recipient, provider response body, or credentials in public logs.
        status=getattr(getattr(exc,"response",None),"status_code","")
        raise RuntimeError(f"Owner inbox test rejected: {type(exc).__name__} {status}") from None
    if not ident:raise RuntimeError("Resend did not return an email ID")
    print(f"Resend accepted one owner inbox test containing {len(stories)} stories; no subscriber writes")
    print("Actual inbox arrival must be confirmed by the owner.")

if __name__=="__main__":main()
