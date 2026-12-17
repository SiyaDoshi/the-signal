import Link from "next/link";import {notFound} from "next/navigation";import {getEdition} from "../../../lib/data";
export const dynamic="force-dynamic";
export const maxDuration=60;
export default async function Edition({params}:{params:Promise<{id:string}>}){const {id}=await params;const brief=await getEdition(id);if(!brief)notFound();return <main className="shell narrow"><Link className="read" href="/archive">← Archive</Link><p className="eyebrow">{brief.edition.date}</p><h1 className="page-title">{brief.edition.title}</h1><div className="brief-list">{brief.stories.map(s=><article key={s.id}><div><p className="eyebrow">{s.category}</p><h3><Link href={"/story/"+s.id}>{s.headline}</Link></h3><p>{s.summary}</p></div></article>)}</div></main>}
