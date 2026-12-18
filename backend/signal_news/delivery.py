"""Personalised sending. Never runs unless ENABLE_EMAIL_DELIVERY is set and a verified
sender exists. Each reader gets the shared essentials plus their own 'For your work'.

  python -m signal_news.delivery daily|weekly          send to confirmed subscribers
  python -m signal_news.delivery preview daily|weekly  publish the web preview of the email only
"""
import argparse
from datetime import datetime, timezone

from .config import Settings, env
from .ingest import stable_id
from .mail import render_edition, send, subscriber_token
from .store import Store


def load(store: Store, kind: str):
    edition = store.latest(kind)
    if not edition:
        return None, {}
    return edition, {s["id"]: s for s in store.stories(edition["story_ids"])}


def publish_preview(store: Store, settings: Settings, kind: str):
    edition, stories = load(store, kind)
    if not edition:
        return None
    body, _ = render_edition(edition, stories, settings, preview=True)
    page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>The Signal — newsletter preview</title></head><body style="margin:0">{body}</body></html>')
    store.ensure_bucket()
    url = store.upload(f"email/{kind}-latest.html", page.encode(), "text/html; charset=utf-8")
    print("Email preview published:", url)
    return url


def deliver(kind: str):
    s = Settings()
    if not (s.sender and s.resend_key and s.subscription_secret):
        raise RuntimeError("Email delivery is not configured")
    store = Store(s)
    edition, stories = load(store, kind)
    if not edition or edition["date"] != datetime.now(timezone.utc).date().isoformat():
        print("No fresh edition; nothing sent")
        return
    limit = min(95, int(env("DAILY_SEND_LIMIT", "90")))  # Resend free tier: 100 emails/day
    rows = store.select("subscribers", confirmed="eq.true", unsubscribed_at="is.null",
                        frequency="in.(" + kind + ",both)", order="email.asc", limit=limit)
    sent = 0
    for row in rows:
        email = row["email"]
        if store.select("deliveries", edition_id="eq." + edition["id"], subscriber_email="eq." + email, limit=1):
            continue
        token = subscriber_token(s, email)
        body, text = render_edition(edition, stories, s, token=token, interests=row.get("interests") or row.get("topics"))
        title = edition.get("day_line") or edition["title"]
        try:
            send(s, email, f"The Signal: {title[:90]}", body, stable_id(edition["id"] + ":" + email), text,
                 unsubscribe=f"{s.public_site}/api/unsubscribe?r={token}")
            store.upsert("deliveries", {"edition_id": edition["id"], "subscriber_email": email},
                         "edition_id,subscriber_email", ignore=True)
            sent += 1
        except Exception as exc:
            print("Delivery failed:", type(exc).__name__)
    print(f"Sent {sent} emails")


def send_test(kind: str):
    """One copy of the latest edition to the owner's RESEND_TEST_TO address only."""
    import time
    from dataclasses import replace
    import httpx
    s = Settings()
    to = env("RESEND_TEST_TO")
    if not (to and s.resend_key):
        missing = [n for n, v in (("RESEND_TEST_TO", to), ("RESEND_API_KEY", s.resend_key)) if not v]
        print("Not sent. Missing GitHub secrets:", ", ".join(missing))
        return
    if not s.sender:  # without a verified domain Resend only sends to the account owner
        s = replace(s, sender="The Signal <onboarding@resend.dev>")
    store = Store(s)
    edition, stories = load(store, kind)
    if not edition:
        raise SystemExit("No edition yet")
    body, text = render_edition(edition, stories, s, preview=True)
    title = edition.get("day_line") or edition["title"]
    try:
        email_id = send(s, to, f"[Test] The Signal: {title[:90]}", body, None, text)
    except httpx.HTTPStatusError as exc:
        raise SystemExit(f"Resend refused: {exc.response.status_code} {exc.response.text[:300].replace(to, '[owner]')}")
    print("Sent test email", email_id)
    for _ in range(6):
        time.sleep(10)
        r = httpx.get(f"https://api.resend.com/emails/{email_id}", headers={"Authorization": "Bearer " + s.resend_key})
        event = r.json().get("last_event") if r.status_code == 200 else f"status {r.status_code}"
        print("Delivery status:", event, flush=True)
        if event in ("delivered", "bounced", "complained", "failed"):
            break


def main():
    p = argparse.ArgumentParser()
    p.add_argument("job", choices=["daily", "weekly", "preview", "test"])
    p.add_argument("kind", nargs="?", choices=["daily", "weekly"])
    a = p.parse_args()
    if a.job == "test":
        send_test(a.kind or "daily")
    elif a.job == "preview":
        s = Settings()
        publish_preview(Store(s), s, a.kind or "daily")
    else:
        deliver(a.job)


if __name__ == "__main__":
    main()
