import type { Brief, Story } from "./types";

// Clearly labelled design-preview content, shown only when no database is configured.
const date = "2026-12-18";
const make = (id: string, headline: string, summary: string, significance: string, category: string, extra: Partial<Story> = {}): Story => ({
  id, headline, summary, significance, category, depth: "standard", detail: [], score: 80, sources: [], published_at: date, demo: true,
  trust: { label: "single", text: "Design preview" }, ...extra,
});

export const demoStories: Story[] = [
  make("preview-lead", "A preview of how a lead story reads in The Signal",
    "This is illustrative text, not reporting. A real lead story says who did what, when, and the key numbers in two or three sentences.",
    "A real story explains, in one or two sentences, why the development matters to people who work in technology.", "AI",
    { depth: "lead", who_affects: [{ group: "Students", effect: "Illustrative: how this changes what is worth learning." }, { group: "Engineers", effect: "Illustrative: what changes in day-to-day work." }] }),
  make("preview-two", "Another illustrative story to show the layout", "Illustrative summary text for the second essential story.", "Illustrative explanation of why it matters.", "Security"),
  make("preview-three", "A third example for the For your work section", "Illustrative summary for a story picked from a reader's interests.", "Illustrative explanation.", "Engineering", { interests: ["dev-tools"] }),
];

export function demoBrief(kind: "daily" | "weekly" = "daily"): Brief {
  return {
    edition: {
      id: `preview-${kind}`, kind, date, title: kind === "daily" ? "The Daily Edition" : "The Weekly Edition", demo: true,
      story_ids: demoStories.map((s) => s.id), day_line: "Design preview: live editions appear here once the database is connected.",
      sections: { essentials: ["preview-lead", "preview-two"], work: ["preview-three"], noticed: [] },
    },
    stories: demoStories,
  };
}
