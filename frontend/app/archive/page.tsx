import Link from "next/link";import {getArchive} from "../../lib/data";
export const dynamic="force-dynamic";
export const maxDuration=60;
export default async function Archive(){const editions=await getArchive();return <main className="shell narrow"><p className="eyebrow">The archive</p><h1 className="page-title">Past editions.</h1><p className="intro">Catch up on earlier developments.</p>{!editions?.length?<p>No editions published yet.</p>:<div className="brief-list">{editions.map(e=><article key={e.id}><div><p className="eyebrow">{e.demo?"Illustrative preview":e.date}</p><h3>{e.title}</h3><p>{e.story_ids.length} stories</p></div><Link className="read" href={e.demo?"/?edition="+e.kind:"/edition/"+e.id}>Read edition →</Link></article>)}</div>}</main>}
