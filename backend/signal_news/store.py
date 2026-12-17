"""Supabase Data API. Secret key stays server-side. No full article storage."""
from datetime import datetime, timedelta, timezone
import httpx
import re
from .models import Story, Edition
from .clustering import similarity

PUBLIC_STORY_FIELDS="id,headline,summary,significance,detail,category,depth,score,sources,facts,published_at,demo"
class Store:
    def __init__(self, settings):
        if not settings.supabase_url or not settings.service_key:
            raise RuntimeError("Configure Supabase URL and secret key")
        self.url=settings.supabase_url+"/rest/v1/"
        self.headers={"apikey":settings.service_key}
        if not settings.service_key.startswith("sb_secret_"):
            self.headers["Authorization"]="Bearer "+settings.service_key
    def call(self,method,path,params=None,data=None,prefer=None):
        headers=dict(self.headers)
        if prefer: headers["Prefer"]=prefer
        with httpx.Client(timeout=30) as c:
            r=c.request(method,self.url+path,headers=headers,params=params,json=data)
            r.raise_for_status()
            return r.json() if r.content else None
    def select(self,table,**params):
        return self.call("GET",table,params=params) or []
    def upsert(self,table,data,conflict=None,ignore=False):
        return self.call("POST",table,params={"on_conflict":conflict} if conflict else None,data=data,
                         prefer="resolution="+("ignore-duplicates" if ignore else "merge-duplicates")+",return=minimal")
    def recent(self,days=30,limit=100):
        cutoff=(datetime.now(timezone.utc)-timedelta(days=days)).isoformat()
        return self.select("stories",select=PUBLIC_STORY_FIELDS,published_at="gte."+cutoff,order="published_at.desc",limit=limit,demo="eq.false")
    def published_daily_stories(self, days=7):
        # Calendar window inclusive of today's UTC edition; orphaned but approved
        # rows from interrupted builds must not silently become weekly news.
        start=(datetime.now(timezone.utc).date()-timedelta(days=days-1)).isoformat()
        editions=self.select("editions",select="story_ids",kind="eq.daily",demo="eq.false",date="gte."+start,order="date.desc",limit=days)
        ids=list(dict.fromkeys(id for edition in editions for id in edition["story_ids"]))
        return self.stories(ids)
    def context(self,query,vector=None):
        if vector:
            try:
                result=self.call("POST","rpc/match_stories",data={"query_embedding":vector,"match_count":4})
                return [r for r in result if r["similarity"]>=0.35]
            except httpx.HTTPError: print("Vector retrieval unavailable; using lexical fallback")
        rows=self.recent(45,120)
        ranked=sorted(rows,key=lambda r:similarity(query,r["headline"]+" "+r["summary"]),reverse=True)
        return [{k:r[k] for k in ("id","headline","summary","published_at")} for r in ranked[:4] if similarity(query,r["headline"]+" "+r["summary"])>=0.08]
    def save_story(self,story,vector):
        data=story.model_dump(mode="json")
        if vector is not None: data["embedding"]=vector
        self.upsert("stories",data,"id",ignore=True)
    def save_edition(self,edition,replace=False):
        self.upsert("editions",edition.model_dump(mode="json"),"id",ignore=not replace)
    def seen(self):
        return {r["source_id"] for r in self.select("seen_sources",select="source_id",limit=5000)}
    def mark_seen(self,ids):
        if ids: self.upsert("seen_sources",[{"source_id":i} for i in sorted(set(ids))],"source_id",ignore=True)
    def cleanup(self):
        cutoff=(datetime.now(timezone.utc)-timedelta(days=45)).isoformat()
        self.call("DELETE","seen_sources",params={"seen_at":"lt."+cutoff})
    def story(self,id):
        return next(iter(self.select("stories",select=PUBLIC_STORY_FIELDS,id="eq."+id,demo="eq.false",limit=1)),None)
    def stories(self,ids):
        # One request per edition instead of one request per story. IDs are generated hashes.
        valid=[i for i in ids if re.fullmatch(r"[a-z0-9-]{1,64}", i)]
        if not valid:return []
        rows=self.select("stories",select=PUBLIC_STORY_FIELDS,id="in.("+",".join(valid)+")",demo="eq.false",limit=len(valid))
        indexed={r["id"]:r for r in rows}
        return [indexed[i] for i in valid if i in indexed]
    def latest(self,kind):
        return next(iter(self.select("editions",kind="eq."+kind,demo="eq.false",order="date.desc",limit=1)),None)
    def archive(self):
        return self.select("editions",demo="eq.false",order="date.desc",limit=40)
