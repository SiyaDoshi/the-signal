// Small per-instance rate limiter. Serverless instances don't share memory, so the
// database-backed daily cap is the real ceiling; this just stops bursts.
const hits = new Map<string, number[]>();
export function allow(key: string, max: number, windowMs: number) {
  const now = Date.now();
  const recent = (hits.get(key) || []).filter((t) => now - t < windowMs);
  if (recent.length >= max) return false;
  recent.push(now);
  hits.set(key, recent);
  if (hits.size > 5000) hits.clear();
  return true;
}
export const clientIp = (req: Request) => (req.headers.get("x-forwarded-for") || "unknown").split(",")[0].trim();
