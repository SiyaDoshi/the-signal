import { archive, editionById } from "../../lib/db";
import { SITE } from "../../lib/options";

export const revalidate = 1800;
const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export async function GET() {
  const editions = (await archive().catch(() => [])).filter((e) => !e.demo).slice(0, 15);
  const items = await Promise.all(editions.map(async (e) => {
    const brief = await editionById(e.id).catch(() => null);
    const list = (brief?.stories || []).map((s) => `<li><a href="${SITE}/story/${s.id}">${esc(s.headline)}</a> — ${esc(s.summary)}</li>`).join("");
    return `<item><title>${esc(`${e.title}, ${e.date}`)}</title><link>${SITE}/edition/${e.id}</link><guid>${SITE}/edition/${e.id}</guid>` +
      `<pubDate>${new Date(e.date + "T06:00:00Z").toUTCString()}</pubDate><description>${esc(`<p>${esc(e.day_line || "")}</p><ul>${list}</ul>`)}</description></item>`;
  }));
  const xml = `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>The Signal</title><link>${SITE}</link>` +
    `<description>The tech news that matters, explained.</description>${items.join("")}</channel></rss>`;
  return new Response(xml, { headers: { "Content-Type": "application/rss+xml; charset=utf-8" } });
}
