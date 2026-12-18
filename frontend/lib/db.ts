import "server-only";
import type { Brief, Edition, Reader, Story } from "./types";
import { demoBrief, demoStories } from "./demo";
import { tokenHash, validToken } from "./token";

// Server-side only. Accepts our own variable names and the ones the Vercel–Supabase integration adds.
const SUPABASE_URL = (process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL || "").replace(/\/$/, "");
const SUPABASE_KEY = process.env.SUPABASE_SECRET_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY || "";
const LEGACY_API = (process.env.BACKEND_URL || "").replace(/\/$/, "");
export const live = Boolean(SUPABASE_URL && SUPABASE_KEY);
export const mode: "supabase" | "legacy" | "demo" = live ? "supabase" : LEGACY_API ? "legacy" : "demo";

function headers(extra: Record<string, string> = {}) {
  const h: Record<string, string> = { apikey: SUPABASE_KEY, "Content-Type": "application/json", ...extra };
  if (!SUPABASE_KEY.startsWith("sb_secret_")) h.Authorization = `Bearer ${SUPABASE_KEY}`;
  return h;
}

export async function rest<T>(path: string, init: RequestInit & { revalidate?: number } = {}): Promise<T> {
  const { revalidate = 300, ...options } = init;
  const fresh = (options.method && options.method !== "GET") || options.cache === "no-store";
  const res = await fetch(`${SUPABASE_URL}/rest/v1/${path}`, {
    ...options,
    headers: headers((options.headers as Record<string, string>) || {}),
    ...(fresh ? { cache: "no-store" as const } : { next: { revalidate } }),
  });
  if (!res.ok) throw new Error(`Database request failed (${res.status})`);
  const text = await res.text();
  return (text ? JSON.parse(text) : null) as T;
}

async function legacy<T>(path: string): Promise<T | null> {
  const res = await fetch(LEGACY_API + path, { next: { revalidate: 300 }, signal: AbortSignal.timeout(50000) });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error("The news archive is temporarily unavailable.");
  return (await res.json()) as T;
}

const safeId = (id: string) => /^[a-z0-9-]{1,64}$/.test(id);

export async function storiesByIds(ids: string[]): Promise<Story[]> {
  const valid = ids.filter(safeId);
  if (!valid.length) return [];
  const rows = await rest<Story[]>(`stories?select=*&id=in.(${valid.join(",")})&demo=eq.false`);
  const byId = new Map(rows.map((r) => [r.id, r]));
  return valid.map((id) => byId.get(id)).filter(Boolean) as Story[];
}

type Sidecar = Partial<Edition> & { stories?: Record<string, Story> };

/** Before the database migration runs, the pipeline keeps the newer edition fields in a JSON file. */
async function sidecar(id: string): Promise<Sidecar | null> {
  try {
    const res = await fetch(`${SUPABASE_URL}/storage/v1/object/public/public-assets/editions/${id}.json`, {
      next: { revalidate: 60 },
    });
    return res.ok ? ((await res.json()) as Sidecar) : null;
  } catch {
    return null;
  }
}

async function brief(edition: Edition | undefined): Promise<Brief | null> {
  if (!edition) return null;
  const stories = await storiesByIds(edition.story_ids);
  if (edition.sections && Object.keys(edition.sections).length) return { edition, stories };
  const extra = await sidecar(edition.id);
  if (!extra) return { edition, stories };
  const { stories: full = {}, ...fields } = extra;
  const merged = { ...fields, ...Object.fromEntries(Object.entries(edition).filter(([, v]) => v != null)) } as Edition;
  return { edition: merged, stories: stories.map((s) => ({ ...s, ...(full[s.id] || {}) })) };
}

export async function latest(kind: "daily" | "weekly"): Promise<Brief | null> {
  if (mode === "demo") return demoBrief(kind);
  if (mode === "legacy") return legacy<Brief>(`/editions/latest?kind=${kind}`);
  const [edition] = await rest<Edition[]>(`editions?kind=eq.${kind}&demo=eq.false&order=date.desc&limit=1`);
  return brief(edition);
}

export async function editionById(id: string): Promise<Brief | null> {
  if (!/^(daily|weekly)-\d{4}-\d{2}-\d{2}$/.test(id)) return null;
  if (mode === "demo") return null;
  if (mode === "legacy") return legacy<Brief>(`/editions/${id}`);
  const [edition] = await rest<Edition[]>(`editions?id=eq.${id}&demo=eq.false&limit=1`);
  return brief(edition);
}

export async function archive(): Promise<Edition[]> {
  if (mode === "demo") return [demoBrief("daily").edition];
  if (mode === "legacy") return (await legacy<Edition[]>("/editions")) || [];
  const query = "&demo=eq.false&order=date.desc&limit=400";
  try {
    return await rest<Edition[]>("editions?select=id,kind,date,title,day_line,story_ids,demo" + query);
  } catch {
    return rest<Edition[]>("editions?select=id,kind,date,title,story_ids,demo" + query);
  }
}

export async function story(id: string): Promise<Story | null> {
  if (!safeId(id)) return null;
  if (mode === "demo") return demoStories.find((s) => s.id === id) || null;
  if (mode === "legacy") return legacy<Story>(`/story/${id}`);
  return (await storiesByIds([id]))[0] || null;
}

/** Earlier and later coverage of the same event, oldest first. */
export async function timeline(s: Story): Promise<Story[]> {
  if (mode !== "supabase" || !s.event_id) return [];
  try {
    return await rest<Story[]>(
      `stories?select=id,headline,summary,published_at&event_id=eq.${encodeURIComponent(s.event_id)}&demo=eq.false&order=published_at.asc&limit=12`,
    );
  } catch {
    return [];
  }
}

export async function since(date: string, limit = 5): Promise<Story[]> {
  if (mode !== "supabase" || !/^\d{4}-\d{2}-\d{2}/.test(date)) return [];
  return rest<Story[]>(
    `stories?select=id,headline,summary,category,published_at,score&published_at=gte.${date}&demo=eq.false&order=score.desc&limit=${limit}`,
    { revalidate: 600 },
  );
}

export async function readerFromToken(token: unknown): Promise<Reader | null> {
  if (mode !== "supabase" || !validToken(token)) return null;
  try {
    const [row] = await rest<Reader[]>(
      `subscribers?select=email,role,field,interests,frequency&token_hash=eq.${tokenHash(token)}&unsubscribed_at=is.null&limit=1`,
      { cache: "no-store" },
    );
    return row || null;
  } catch {
    return null;
  }
}
