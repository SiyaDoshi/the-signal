import {NextResponse} from "next/server";
export async function GET(){
 const url=process.env.BACKEND_URL;
 if(!url)return NextResponse.json({open:false});
 try{
  const r=await fetch(url.replace(/\/$/,"")+"/health",{cache:"no-store",signal:AbortSignal.timeout(35000)});
  const data=await r.json();
  return NextResponse.json({open:r.ok&&data.subscriptions_open===true});
 }catch{return NextResponse.json({open:false})}
}
export async function POST(request:Request){const url=process.env.BACKEND_URL; if(!url)return NextResponse.json({message:"Subscriptions will open when the live service is ready."},{status:503});try{const body=await request.json();const {action,...payload}=body;if(!["subscribe","confirm","unsubscribe"].includes(action))return NextResponse.json({message:"Invalid request"},{status:400});const r=await fetch(url.replace(/\/$/,"")+"/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload),signal:AbortSignal.timeout(35000)});const d=await r.json();return NextResponse.json({message:typeof d.message==="string"?d.message:typeof d.detail==="string"?d.detail:"Please check your information."},{status:r.status})}catch{return NextResponse.json({message:"Service unavailable. Try again later."},{status:503})}}
