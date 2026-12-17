from typing import Literal
import re
import secrets
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from dataclasses import replace
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .config import Settings
from .models import CATEGORIES
from .demo import preview
from .store import Store
from .mail import token_hash, confirmation, subscriber_token, render_edition

s=Settings()
app=FastAPI(title="The Signal",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=list(s.cors),allow_methods=["GET","POST"],allow_headers=["Content-Type"])

def db():return Store(s)
def subscriptions_open():
    return not s.demo and s.subscriptions_enabled and bool(s.resend_key and s.sender and s.public_site and s.subscription_secret)

@app.get("/health")
def health():return {"status":"ok","demo":s.demo,"subscriptions_open":subscriptions_open()}
@app.get("/editions/latest")
def latest(kind:Literal["daily","weekly"]="daily"):
    if s.demo:
        e,stories=preview()
        return {"edition":e.model_copy(update={"kind":kind,"title":"The Weekly Edition" if kind=="weekly" else e.title}),"stories":stories}
    try:
        store=db();e=store.latest(kind)
        if not e:raise HTTPException(404,"No published edition yet")
        return {"edition":e,"stories":store.stories(e["story_ids"])}
    except httpx.HTTPError:raise HTTPException(503,"News archive temporarily unavailable")
@app.get("/editions")
def archive():
    if s.demo:return [preview()[0]]
    return db().archive()
@app.get("/story/{id}")
def get_story(id:str):
    if not re.fullmatch(r"[a-z0-9-]{1,64}",id):raise HTTPException(404)
    if s.demo:row=next((x for x in preview()[1] if x.id==id),None)
    else:row=db().story(id)
    if row is None:raise HTTPException(404,"Story not found")
    return row

class Subscribe(BaseModel):
    email:str=Field(max_length=254)
    frequency:Literal["daily","weekly"]="weekly"
    topics:list[str]=Field(default_factory=list,max_length=7)
class Token(BaseModel):
    token:str=Field(min_length=20,max_length=128)

@app.post("/subscribe")
def subscribe(req:Subscribe):
    email=req.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise HTTPException(422,"Enter a valid email")
    if any(i not in CATEGORIES for i in req.topics):raise HTTPException(422,"Invalid topics")
    if not subscriptions_open():raise HTTPException(503,"Subscriptions are not open yet")
    # Do not reset an existing confirmed subscription or allow repeated confirmation spam.
    store=db()
    existing=store.select("subscribers",email="eq."+email,limit=1)
    if existing:return {"message":"If eligible, check your inbox for confirmation."}
    token=subscriber_token(s,email)
    data={"email":email,"frequency":req.frequency,"topics":list(dict.fromkeys(req.topics)),"token_hash":token_hash(token)}
    try:
        store.upsert("subscribers",data,"email",ignore=True)
        confirmation(s,email,token)
    except Exception:raise HTTPException(503,"Confirmation could not be sent. Contact the publication if this persists.")
    return {"message":"Check your inbox to confirm."}
@app.post("/confirm")
def confirm(req:Token):
    if s.demo:raise HTTPException(503,"Preview only")
    db().call("PATCH","subscribers",params={"token_hash":"eq."+token_hash(req.token),"unsubscribed_at":"is.null"},data={"confirmed":True})
    return {"message":"Confirmation request processed."}
@app.post("/unsubscribe")
def unsubscribe(req:Token):
    from datetime import datetime,timezone
    if s.demo:raise HTTPException(503,"Preview only")
    db().call("PATCH","subscribers",params={"token_hash":"eq."+token_hash(req.token)},data={"confirmed":False,"unsubscribed_at":datetime.now(timezone.utc).isoformat()})
    return {"message":"Unsubscribe request processed."}

@app.get("/editions/{id}")
def get_edition(id:str):
    if s.demo:raise HTTPException(404)
    if not re.fullmatch(r"(daily|weekly)-\d{4}-\d{2}-\d{2}",id):raise HTTPException(404)
    store=db();e=next(iter(store.select("editions",id="eq."+id,demo="eq.false",limit=1)),None)
    if not e:raise HTTPException(404)
    return {"edition":e,"stories":store.stories(e["story_ids"])}


@app.get("/newsletter/preview",response_class=HTMLResponse)
def newsletter_preview(kind:Literal["daily","weekly"]="weekly"):
    # Public read-only illustration of the exact mail template; never calls Resend.
    data=latest(kind)
    edition=data["edition"]
    if hasattr(edition,"model_dump"):edition=edition.model_dump(mode="json")
    stories=[x.model_dump(mode="json") if hasattr(x,"model_dump") else x for x in data["stories"]]
    preview_settings=replace(s,public_site=s.public_site or "https://the-signal-teal.vercel.app")
    result=render_edition(edition,stories,preview_settings,"",preview=True)
    return HTMLResponse('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Signal — Newsletter preview</title></head><body style="margin:0">'+result+'</body></html>')
