export const dynamic = "force-dynamic";
export const maxDuration = 60;
export async function GET(request: Request){
 const api=process.env.BACKEND_URL;
 const kind=new URL(request.url).searchParams.get("kind")==="daily"?"daily":"weekly";
 if(!api)return new Response("The live preview is not configured yet.",{status:503});
 try {
  const r=await fetch(api.replace(/\/$/,"")+"/newsletter/preview?kind="+kind,{cache:"no-store",signal:AbortSignal.timeout(50000)});
  if(r.status===404)return new Response("This edition has not been published yet.",{status:404});
  if(!r.ok)throw new Error("Preview unavailable");
  return new Response(await r.text(),{headers:{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store","Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'","X-Content-Type-Options":"nosniff"}});
 } catch { return new Response("The news service is waking up. Please try again shortly.",{status:503}); }
}
