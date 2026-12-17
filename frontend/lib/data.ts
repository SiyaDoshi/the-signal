export type Source={id:string;title:string;publisher:string;url:string;date:string}
export type Story={id:string;headline:string;summary:string;significance:string;detail:string[];category:string;depth:"lead"|"standard"|"brief";score:number;sources:Source[];published_at:string;demo:boolean}
export type Edition={id:string;kind:"daily"|"weekly";date:string;title:string;story_ids:string[];trend:string;demo:boolean}
export type Brief={edition:Edition;stories:Story[]}
export const categories=["AI","Engineering","Big Tech","Startups","Security","Research","Business"]
const api=process.env.BACKEND_URL
const date="2026-12-16"
const story=(id:string,headline:string,summary:string,significance:string,category:string,depth:Story["depth"],detail:string[]=[]):Story=>({id,headline,summary,significance,category,depth,detail,score:85,sources:[],published_at:date,demo:true})
const sample=[
 story("agents","Beyond the chatbot.","AI systems are moving from individual assistants to coordinated teams of specialized agents. What happens when the work is no longer a single conversation?","Reliable collaboration, evidence and handoffs matter more than the number of agents.","AI","lead",["A well-designed agent system assigns distinct responsibilities to each component and makes the handoff between them explicit.","The central question is whether collaboration improves quality enough to justify its cost. This example illustrates the publication's reading format, not a reported news event."]),
 story("open-source","Better tools, less friction.","A fictional developer tooling update illustrates how small improvements can reshape the everyday software workflow.","Developer productivity depends on reliable tools, not just new features.","Engineering","standard",["Live coverage would include release notes, context and limitations."]),
 story("chips","The changing cost of computing.","An illustrative industry briefing examines how infrastructure decisions affect the economics of AI.","Infrastructure costs shape what teams can afford to build.","Big Tech","standard"),
 story("research","Measuring what really matters.","A sample research update explores how evaluation can identify failures that conventional benchmarks miss.","Better evaluation makes AI systems easier to improve.","Research","brief"),
 story("security","Security starts earlier.","A fictional security update highlights the value of reviews throughout development.","Early detection can prevent avoidable rework.","Security","brief"),
]
export function demoBrief(kind:"daily"|"weekly"="weekly"):Brief {return {edition:{id:"preview-"+kind,kind,date,title:kind==="daily"?"The Daily Edition":"The Weekly Edition",story_ids:sample.map(s=>s.id),trend:"",demo:true},stories:sample}}
async function request<T>(path:string):Promise<T|null>{
 if(!api)return null;
 const r=await fetch(api.replace(/\/$/,"")+path,{cache:"no-store",signal:AbortSignal.timeout(50000)});if(r.status===404)return null;if(!r.ok)throw new Error("The news archive is temporarily unavailable.");return await r.json() as T
}
export async function getBrief(kind:"daily"|"weekly"){return api?await request<Brief>("/editions/latest?kind="+kind):demoBrief(kind)}
export async function getStory(id:string){return api?await request<Story>("/story/"+encodeURIComponent(id)):sample.find(x=>x.id===id)??null}
export async function getArchive(){return api?await request<Edition[]>("/editions"): [demoBrief().edition,demoBrief("daily").edition]}

export async function getEdition(id:string){return api?await request<Brief>("/editions/"+encodeURIComponent(id)):null}
