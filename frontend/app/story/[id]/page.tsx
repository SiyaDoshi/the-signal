import Link from "next/link";
import {notFound} from "next/navigation";
import {getStory} from "../../../lib/data";
export const dynamic="force-dynamic";
export const maxDuration=60;
export default async function StoryPage({params}:{params:Promise<{id:string}>}){const {id}=await params;const s=await getStory(id);if(!s)notFound();return <main className="shell narrow article"><Link className="read" href="/">← Back to briefing</Link><p className="eyebrow">{s.category}{s.demo?" · Design preview":""}</p><h1 className="page-title">{s.headline}</h1><p className="intro">{s.summary}</p><div className="article-body"><h2>Why it matters</h2><p>{s.significance}</p>{s.detail.map((p,i)=><p key={i}>{p}</p>)}</div><section className="section"><div className="section-heading"><h2>Sources</h2></div>{s.demo?<p>This is a fictional preview, so there are no original news sources.</p>:<div className="brief-list">{s.sources.map(x=><article key={x.id}><div><p className="eyebrow">{x.publisher}</p><a target="_blank" rel="noreferrer" href={x.url}>{x.title}</a></div><span aria-hidden="true">↗</span></article>)}</div>}</section></main>}
