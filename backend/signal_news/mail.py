"""Opt-in email only. No real delivery until a verified sender is configured."""
import html
import secrets
import hashlib
import hmac
from datetime import date
from urllib.parse import quote, urlsplit
import httpx

def subscriber_token(settings,email):
    if not settings.subscription_secret:raise RuntimeError('Subscription secret not configured')
    return hmac.new(settings.subscription_secret.encode(),email.encode(),hashlib.sha256).hexdigest()

def token_hash(token):return hashlib.sha256(token.encode()).hexdigest()

def send(settings,to,subject,body,key=None):
    if not (settings.resend_key and settings.sender):raise RuntimeError("Email delivery not configured")
    headers={"Authorization":"Bearer "+settings.resend_key}
    if key:headers["Idempotency-Key"]=key
    with httpx.Client(timeout=20) as c:
        r=c.post("https://api.resend.com/emails",headers=headers,json={"from":settings.sender,"to":[to],"subject":subject,"html":body})
        r.raise_for_status()
        return r.json().get("id")

def confirmation(settings,email,token):
    url=html.escape(settings.public_site+"/subscribe?confirm="+token,quote=True)
    send(settings,email,"Confirm your subscription to The Signal",f'<p>Confirm your requested subscription.</p><p><a href="{url}">Confirm subscription</a></p><p>If you did not request this, ignore this email.</p>')

# Inline styles and presentation tables are deliberately shared by the preview and
# the delivered email. No web fonts, scripts, remote images or tracking pixels.
INK = "#272825"
PAPER = "#fbf9f5"
MUTED = "#5f6059"
ACCENT = "#713b43"
LINE = "#d8d2c9"
LINK = f"color:{ACCENT};text-decoration:underline;font-weight:bold"
SERIF = "Georgia,'Times New Roman',serif"
SANS = "Arial,Helvetica,sans-serif"


def edition_date(value):
    try:
        parsed = date.fromisoformat(str(value))
        return f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"
    except ValueError:
        return str(value)


def original_sources(story):
    links = []
    for source in story.get("sources", [])[:2]:
        url = source.get("url", "")
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme in ("https", "http") and parsed.hostname and not parsed.username:
            links.append(f'<a style="{LINK}" href="{html.escape(url, quote=True)}">{html.escape(source.get("publisher", "Source"))}</a>')
    if not links:
        return ""
    return f'<p style="font:13px/1.55 {SANS};color:{MUTED};margin:12px 0 0">Sources: '+" &nbsp;·&nbsp; ".join(links)+"</p>"


def story_section(story, site, lead=False):
    esc = html.escape
    headline = esc(story["headline"])
    url = esc(site+"/story/"+quote(story["id"], safe=""), quote=True)
    category = esc(story["category"])
    label = "The big story &nbsp;·&nbsp; " + category if lead else category
    heading_size = "30px" if lead else "24px"
    significance = story["significance"]
    # Some older preview fixtures already include the label.
    if significance.lower().startswith("why it matters:"):
        significance = significance[len("why it matters:"):].lstrip()
    return f'''<tr><td bgcolor="{PAPER}" style="padding:26px 22px 27px;border-bottom:1px solid {LINE}">
      <p style="font:700 11px/1.5 {SANS};letter-spacing:1.4px;text-transform:uppercase;color:{ACCENT};margin:0 0 9px">{label}</p>
      <h2 style="font:normal {heading_size}/1.2 {SERIF};color:{INK};letter-spacing:-0.5px;margin:0 0 14px"><a href="{url}" style="color:{INK};text-decoration:none">{headline}</a></h2>
      <p style="font:16px/1.65 {SANS};color:{INK};margin:0 0 15px">{esc(story["summary"])}</p>
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"><tr><td bgcolor="#f0ece5" style="border-left:3px solid {ACCENT};padding:11px 13px;font:14px/1.6 {SANS};color:{INK}"><strong style="color:{ACCENT}">Why it matters.</strong> {esc(significance)}</td></tr></table>
      <p style="font:14px/1.5 {SANS};margin:17px 0 0"><a href="{url}" aria-label="Read the story: {esc(story['headline'], quote=True)}" style="{LINK}">Read the story</a> <span aria-hidden="true" style="color:{ACCENT}">&#8594;</span></p>
      {original_sources(story)}
    </td></tr>'''


def render_edition(edition, stories, settings, unsubscribe, preview=False, test_delivery=False):
    esc = html.escape
    site = settings.public_site.rstrip("/")
    demo = bool(edition.get("demo")) or any(s.get("demo") for s in stories)
    if demo and not preview:
        raise ValueError("Illustrative editions cannot be mailed")
    count = len(stories)
    date_label = esc(edition_date(edition["date"]))
    edition_title = esc(edition["title"])
    issue_url = esc(site + ("/edition/"+quote(edition["id"], safe="") if edition.get("id") and not demo else "/"), quote=True)
    preview_label = "Test newsletter" if test_delivery else "Newsletter preview"
    note = f'<p style="text-align:center;font:12px/1.6 {SANS};color:{MUTED};margin:0 0 14px">{preview_label} &nbsp;·&nbsp; <a style="{LINK}" href="{issue_url}">View web edition</a></p>' if (preview or test_delivery) else ""
    demo_notice = f'<tr><td bgcolor="#f0ece5" style="padding:12px 22px;color:{MUTED};font:13px/1.5 {SANS}">Illustrative stories — not current reporting.</td></tr>' if demo else ""
    sections = []
    for i, story in enumerate(stories):
        if i == 1:
            sections.append(f'<tr><td bgcolor="{PAPER}" style="padding:21px 22px 0;font:normal 21px/1.25 {SERIF};color:{INK}">On our radar</td></tr>')
        sections.append(story_section(story, site, lead=i == 0))
    if not sections:
        sections.append(f'<tr><td style="padding:24px 22px;font:16px/1.6 {SANS};color:{MUTED}">No stories have been published in this edition.</td></tr>')
    footer = "Test email only. You have not been subscribed." if test_delivery else "Newsletter preview. No email was sent." if preview else f'<a style="{LINK}" href="{esc(unsubscribe, quote=True)}">Unsubscribe</a>'
    return f'''<div style="background:#efece6;padding:20px 12px;color:{INK}">
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"><tr><td align="center">
        <!--[if mso]><table role="presentation" width="640" cellspacing="0" cellpadding="0" border="0"><tr><td><![endif]-->
        <div style="max-width:640px;margin:0 auto;text-align:left">{note}
          <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="{PAPER}" style="border:1px solid {LINE};border-top:5px solid {ACCENT};background:{PAPER}">
            <tr><td align="center" style="padding:29px 22px 22px">
              <p style="font:700 11px/1.4 {SANS};letter-spacing:2px;text-transform:uppercase;color:{ACCENT};margin:0 0 7px">{edition_title}</p>
              <h1 style="font:normal 49px/1.08 {SERIF};letter-spacing:-2.6px;color:{INK};margin:0">The Signal<span style="color:{ACCENT}">.</span></h1>
              <p style="font:italic 17px/1.4 {SERIF};color:{MUTED};margin:8px 0 0">A clearer view of technology.</p>
            </td></tr>
            <tr><td style="padding:0 22px"><table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="border-top:1px solid {INK};border-bottom:1px solid {LINE}"><tr>
              <td style="padding:12px 0;font:13px/1.5 {SANS};color:{MUTED}">{date_label}</td>
              <td align="right" style="padding:12px 0;font:13px/1.5 {SANS};color:{MUTED}">{count} {"story" if count == 1 else "stories"}</td>
            </tr></table></td></tr>
            {demo_notice}{''.join(sections)}
            <tr><td align="center" bgcolor="#f0ece5" style="padding:23px 22px;font:13px/1.6 {SANS};color:{MUTED}"><p style="margin:0 0 7px"><a style="{LINK}" href="{issue_url}">Read the web edition</a></p><p style="margin:0">{footer}</p></td></tr>
          </table>
        </div>
        <!--[if mso]></td></tr></table><![endif]-->
      </td></tr></table>
    </div>'''
