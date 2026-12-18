"""Email rendering and sending. Opt-in only; nothing is sent unless delivery is enabled.

The template is table-based with inline styles so it renders in Gmail, Outlook and
Apple Mail. No web fonts, remote images, scripts or tracking pixels.
"""
import hashlib
import hmac
import html
from datetime import date
from urllib.parse import quote, urlsplit

import httpx

INK = "#22231f"
PAPER = "#fbf9f4"
MUTED = "#63645c"
ACCENT = "#7a2e3a"
LINE = "#e2ddd3"
SOFT = "#f3efe7"
SERIF = "Georgia,'Times New Roman',serif"
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
TRUST_COLOR = {"confirmed": "#2f6b4f", "reported": "#2f5a7a", "single": "#8a6a1f", "disputed": "#9b2c2c"}


def subscriber_token(settings, email):
    if not settings.subscription_secret:
        raise RuntimeError("Subscription secret not configured")
    return hmac.new(settings.subscription_secret.encode(), email.encode(), hashlib.sha256).hexdigest()


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def send(settings, to, subject, body, key=None, text=None, unsubscribe=None):
    if not (settings.resend_key and settings.sender):
        raise RuntimeError("Email delivery not configured")
    headers = {"Authorization": "Bearer " + settings.resend_key}
    if key:
        headers["Idempotency-Key"] = key
    payload = {"from": settings.sender, "to": [to], "subject": subject, "html": body}
    if text:
        payload["text"] = text
    if unsubscribe:
        payload["headers"] = {"List-Unsubscribe": f"<{unsubscribe}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    with httpx.Client(timeout=20) as c:
        r = c.post("https://api.resend.com/emails", headers=headers, json=payload)
        r.raise_for_status()
        return r.json().get("id")


def confirmation(settings, email, token):
    url = html.escape(settings.public_site + "/subscribe/confirm?t=" + token, quote=True)
    body = (f'<div style="font:16px/1.6 {SANS};color:{INK};max-width:520px">'
            f'<p style="font:normal 28px/1.2 {SERIF};margin:0 0 16px">The Signal<span style="color:{ACCENT}">.</span></p>'
            f'<p>Please confirm you want to receive The Signal.</p>'
            f'<p><a href="{url}" style="display:inline-block;background:{INK};color:#fff;padding:12px 20px;text-decoration:none">Confirm subscription</a></p>'
            f'<p style="color:{MUTED};font-size:13px">If you didn\'t ask for this, ignore this email and nothing will happen.</p></div>')
    send(settings, email, "Confirm your subscription to The Signal", body,
         text=f"Confirm your subscription to The Signal: {settings.public_site}/subscribe/confirm?t={token}")


def edition_date(value):
    try:
        d = date.fromisoformat(str(value))
        return f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}, {d.year}"
    except ValueError:
        return str(value)


def safe_url(url: str) -> str | None:
    try:
        p = urlsplit(url)
    except ValueError:
        return None
    return url if p.scheme in ("https", "http") and p.hostname and not p.username else None


def _sources(story):
    links = []
    for s in story.get("sources", [])[:3]:
        url = safe_url(s.get("url", ""))
        if url:
            links.append(f'<a href="{html.escape(url, quote=True)}" style="color:{MUTED};text-decoration:underline">'
                         f'{html.escape(s.get("publisher", "Source"))}</a>')
    return " &nbsp;·&nbsp; ".join(links)


def _story(story, site, ref, lead=False):
    e = html.escape
    url = e(f"{site}/story/{quote(story['id'], safe='')}{ref}", quote=True)
    trust = story.get("trust") or {}
    trust_html = ""
    if trust.get("text"):
        color = TRUST_COLOR.get(trust.get("label"), MUTED)
        trust_html = f' &nbsp;<span style="color:{color};font-weight:600">● {e(trust["text"])}</span>'
    who = ""
    if story.get("who_affects"):
        items = "".join(f'<tr><td style="padding:3px 0;font:14px/1.55 {SANS};color:{INK}"><strong>{e(a["group"])}:</strong> {e(a["effect"])}</td></tr>'
                        for a in story["who_affects"][:3])
        who = (f'<p style="font:600 11px/1.4 {SANS};letter-spacing:1.2px;text-transform:uppercase;color:{MUTED};margin:14px 0 4px">Who it affects</p>'
               f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">{items}</table>')
    size = "27px" if lead else "22px"
    return f'''<tr><td style="padding:24px 28px;border-bottom:1px solid {LINE}">
  <p style="font:600 11px/1.4 {SANS};letter-spacing:1.2px;text-transform:uppercase;color:{ACCENT};margin:0 0 8px">{e(story.get("category", ""))}<span style="text-transform:none;letter-spacing:0;font-weight:400">{trust_html}</span></p>
  <h2 style="font:normal {size}/1.22 {SERIF};color:{INK};margin:0 0 12px"><a href="{url}" style="color:{INK};text-decoration:none">{e(story["headline"])}</a></h2>
  <p style="font:16px/1.65 {SANS};color:{INK};margin:0 0 14px">{e(story["summary"])}</p>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"><tr><td style="background:{SOFT};border-left:3px solid {ACCENT};padding:11px 14px;font:15px/1.6 {SANS};color:{INK}"><strong style="color:{ACCENT}">Why it matters.</strong> {e(story["significance"])}</td></tr></table>
  {who}
  <p style="font:13px/1.6 {SANS};color:{MUTED};margin:14px 0 0"><a href="{url}" style="color:{ACCENT};font-weight:600;text-decoration:none">Read more &#8594;</a> &nbsp;&nbsp; {_sources(story)}</p>
</td></tr>'''


def _heading(text, note=""):
    note_html = f'<span style="font:13px {SANS};color:{MUTED}"> &nbsp;{html.escape(note)}</span>' if note else ""
    return (f'<tr><td style="padding:26px 28px 2px"><p style="font:normal 13px/1.4 {SANS};letter-spacing:2px;text-transform:uppercase;'
            f'color:{INK};margin:0;border-top:2px solid {INK};padding-top:10px">{html.escape(text)}{note_html}</p></td></tr>')


def _block(title, text):
    e = html.escape
    return (f'<tr><td style="padding:22px 28px;border-bottom:1px solid {LINE}"><p style="font:600 11px/1.4 {SANS};letter-spacing:1.2px;'
            f'text-transform:uppercase;color:{ACCENT};margin:0 0 8px">{e(title)}</p>'
            f'<p style="font:16px/1.7 {SERIF};color:{INK};margin:0">{e(text)}</p></td></tr>')


def personal_work(work_stories, interests, limit=3):
    """For your work: the edition's interest stories that match the reader, best first."""
    if not interests:
        return work_stories[:limit]
    matched = [s for s in work_stories if set(s.get("interests") or []) & set(interests)]
    return matched[:limit]


def render_edition(edition, stories, settings, *, token="", interests=None, preview=False):
    """stories: dict id -> story row. Returns (html, text)."""
    e = html.escape
    site = settings.public_site.rstrip("/")
    ref = f"?r={token}" if token else ""
    sec = edition.get("sections") or {}
    essentials = [stories[i] for i in sec.get("essentials", edition.get("story_ids", [])) if i in stories]
    work_all = [stories[i] for i in sec.get("work", []) if i in stories]
    work = personal_work(work_all, interests) if not preview else work_all[:3]
    noticed = sec.get("noticed", [])
    audio = sec.get("audio") or {}
    edition_url = f"{site}/edition/{quote(edition['id'], safe='')}{ref}"
    kind = "Weekly edition" if edition["kind"] == "weekly" else "Daily edition"
    rows = []
    if audio.get("url"):
        minutes = max(1, round(audio.get("duration", 300) / 60))
        rows.append(f'<tr><td style="padding:0 28px 4px"><a href="{e(edition_url, quote=True)}#listen" style="display:inline-block;'
                    f'border:1px solid {INK};padding:9px 16px;font:600 13px {SANS};color:{INK};text-decoration:none">'
                    f'&#9654;&nbsp; Listen to this edition · {minutes} min</a></td></tr>')
    trend = sec.get("trend")
    if trend:
        rows.append(_block("Trend of the week · " + trend.get("title", ""), trend.get("text", "")))
    rows.append(_heading("The essentials" if edition["kind"] == "daily" else "The week's biggest stories"))
    rows += [_story(s, site, ref, lead=i == 0) for i, s in enumerate(essentials)]
    if edition.get("career_signal"):
        rows.append(_block("Career signal", edition["career_signal"]))
    if work:
        rows.append(_heading("For your work", "picked from your interests" if interests else ""))
        rows += [_story(s, site, ref) for s in work]
    if noticed:
        items = "".join(f'<tr><td style="padding:6px 0;font:15px/1.5 {SANS};color:{INK};border-bottom:1px solid {LINE}">'
                        f'<a href="{e(n["url"], quote=True)}" style="color:{INK};text-decoration:none">{e(n["title"])}</a> '
                        f'<span style="color:{MUTED};font-size:13px">· {e(n.get("publisher", ""))}</span></td></tr>'
                        for n in noticed if safe_url(n.get("url", "")))
        rows.append(_heading("Also noticed"))
        rows.append(f'<tr><td style="padding:6px 28px 20px"><table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">{items}</table></td></tr>')
    if preview:
        footer = "Preview of the newsletter. No email was sent."
    else:
        fb = f"{site}/api/feedback?e={quote(edition['id'])}&r={token}"
        footer = (f'Was this edition useful? <a href="{e(fb, quote=True)}&u=1" style="color:{ACCENT}">Yes</a> · '
                  f'<a href="{e(fb, quote=True)}&u=0" style="color:{ACCENT}">No</a><br>'
                  f'<a href="{e(site + "/preferences?r=" + token, quote=True)}" style="color:{MUTED}">Change your interests</a> · '
                  f'<a href="{e(site + "/unsubscribe?r=" + token, quote=True)}" style="color:{MUTED}">Unsubscribe</a>')
    body = f'''<div style="background:#eeeae2;padding:24px 10px">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"><tr><td align="center">
<table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;background:{PAPER};border-top:4px solid {ACCENT}">
  <tr><td style="padding:30px 28px 6px">
    <p style="font:normal 40px/1 {SERIF};letter-spacing:-1.5px;color:{INK};margin:0"><a href="{e(edition_url, quote=True)}" style="color:{INK};text-decoration:none">The Signal<span style="color:{ACCENT}">.</span></a></p>
    <p style="font:13px/1.5 {SANS};color:{MUTED};margin:10px 0 0">{kind} · {e(edition_date(edition["date"]))}</p>
  </td></tr>
  {f'<tr><td style="padding:12px 28px 18px"><p style="font:italic 19px/1.5 {SERIF};color:{INK};margin:0">{e(edition.get("day_line", ""))}</p></td></tr>' if edition.get("day_line") else ''}
  {"".join(rows)}
  <tr><td style="padding:24px 28px 30px;font:13px/1.7 {SANS};color:{MUTED};text-align:center">
    <p style="margin:0 0 8px"><a href="{e(edition_url, quote=True)}" style="color:{ACCENT};font-weight:600">Read on the web</a></p>
    <p style="margin:0">{footer}</p>
  </td></tr>
</table></td></tr></table></div>'''
    return body, render_text(edition, essentials, work, noticed, site, ref)


def render_text(edition, essentials, work, noticed, site, ref):
    out = [f"THE SIGNAL — {edition_date(edition['date'])}", ""]
    if edition.get("day_line"):
        out += [edition["day_line"], ""]
    for title, items in (("THE ESSENTIALS", essentials), ("FOR YOUR WORK", work)):
        if not items:
            continue
        out += [title, ""]
        for s in items:
            out += [s["headline"], s["summary"], "Why it matters: " + s["significance"]]
            out += [f"{a['group']}: {a['effect']}" for a in s.get("who_affects") or []]
            out += [f"{site}/story/{s['id']}{ref}", ""]
    if edition.get("career_signal"):
        out += ["CAREER SIGNAL", edition["career_signal"], ""]
    if noticed:
        out += ["ALSO NOTICED"] + [f"- {n['title']} ({n['url']})" for n in noticed] + [""]
    out.append(f"Read on the web: {site}/edition/{edition['id']}{ref}")
    return "\n".join(out)
