"""Opt-in email only. No real delivery until a verified sender is configured."""
import html
import secrets
import hashlib
import hmac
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

def render_edition(edition,stories,settings,unsubscribe,preview=False):
    esc=html.escape
    def references(story):
        links=[]
        for source in story.get("sources",[])[:2]:
            url=source.get("url","")
            if url.startswith(("https://","http://")):
                links.append(f'<a style="color:#713b43" href="{esc(url,quote=True)}">{esc(source.get("publisher","Source"))}</a>')
        return '<p style="font:12px Arial;color:#64665f">Sources: '+ ' · '.join(links)+'</p>' if links else ""
    sections="".join(f'<tr><td style="padding:20px 0;border-bottom:1px solid #dedbd4"><p style="color:#713b43;font:12px Arial">{esc(s["category"])}</p><h2 style="font:26px Georgia;color:#222">{esc(s["headline"])}</h2><p style="font:16px/1.6 Arial">{esc(s["summary"])}</p><p style="font:14px/1.5 Arial">{esc(s["significance"])}</p><a style="color:#713b43" href="{esc(settings.public_site+"/story/"+s["id"],quote=True)}">Read the story</a>{references(s)}</td></tr>' for s in stories)
    footer = '<p>Newsletter preview. No email was sent.</p>' if preview else f'<a href="{esc(unsubscribe,quote=True)}">Unsubscribe</a>'
    note = '<p style="font:12px Arial;color:#713b43;text-transform:uppercase;letter-spacing:.09em">Newsletter preview</p>' if preview else ""
    return f'<div style="background:#f7f5ef;padding:24px;color:#242724"><table role="presentation" width="100%" style="max-width:620px;margin:auto"><tr><td style="text-align:center;padding:18px;border-bottom:1px solid #222">{note}<h1 style="font:42px Georgia;margin:0">The Signal.</h1><p>{esc(edition["title"])} · {esc(str(edition["date"]))}</p></td></tr>{sections}<tr><td style="padding:24px 0;font:12px Arial">{footer}</td></tr></table></div>'
