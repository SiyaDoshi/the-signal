"use client";
export default function ErrorPage({reset}:{error:Error&{digest?:string};reset:()=>void}){
 return <main className="shell narrow empty"><h1 className="page-title">The briefing is taking a moment.</h1><p>The news service may be waking up. Please try again shortly.</p><button className="filled" style={{marginTop:20}} onClick={reset}>Try again</button></main>
}
