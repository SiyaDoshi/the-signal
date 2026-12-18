// The latest email exactly as subscribers receive it (generic version, no personal section).
export const revalidate = 600;

export async function GET(req: Request) {
  const kind = new URL(req.url).searchParams.get("kind") === "weekly" ? "weekly" : "daily";
  const base = (process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL || "").replace(/\/$/, "");
  if (!base) return new Response("Newsletter preview isn't available yet.", { status: 404 });
  const res = await fetch(`${base}/storage/v1/object/public/public-assets/email/${kind}-latest.html`, { next: { revalidate: 600 } });
  if (!res.ok) return new Response("Newsletter preview isn't available yet.", { status: 404 });
  return new Response(await res.text(), { headers: { "Content-Type": "text/html; charset=utf-8", "X-Robots-Tag": "noindex" } });
}
