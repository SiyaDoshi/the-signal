"""One explicit Resend simulation using the provider's fixed virtual test recipient.
No subscriber is created, no real email address is accepted, and no delivery ledger is written.
"""
from dataclasses import replace
from .config import Settings
from .store import Store
from .mail import render_edition, send

TEST_RECIPIENT = "delivered@resend.dev"
TEST_SENDER = "The Signal Test <onboarding@resend.dev>"

def main():
    settings=Settings()
    if not settings.resend_key:
        raise RuntimeError("Configure RESEND_API_KEY in GitHub Actions")
    store=Store(settings)
    edition=store.latest("weekly") or store.latest("daily")
    if not edition or edition.get("demo"):
        raise RuntimeError("A real edition is required for this provider test")
    stories=store.stories(edition["story_ids"])
    if not stories:
        raise RuntimeError("Edition has no stories")
    settings=replace(settings,sender=TEST_SENDER,public_site="https://the-signal-teal.vercel.app")
    # Inactive link: this is a provider simulator, not an opt-in subscriber.
    body=render_edition(edition,stories,settings,settings.public_site+"/subscribe")
    ident=send(settings,TEST_RECIPIENT,"[TEST] The Signal — Newsletter preview",body)
    if not ident:raise RuntimeError("Resend did not return an email ID")
    print("Resend accepted simulated newsletter:",len(stories),"stories; no real recipients or subscriber writes")

if __name__=="__main__":main()
