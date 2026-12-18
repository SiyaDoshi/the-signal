export type Source = { id: string; title: string; publisher: string; url: string; date: string; kind?: string };
export type Affected = { group: string; effect: string };
export type Trust = { label?: "confirmed" | "reported" | "single" | "disputed"; text?: string; outlets?: number };
export type Story = {
  id: string;
  headline: string;
  summary: string;
  significance: string;
  detail: string[];
  category: string;
  depth: "lead" | "standard" | "brief";
  score: number;
  sources: Source[];
  facts?: { text?: string; claim?: string; source_ids: string[] }[];
  published_at: string;
  demo: boolean;
  who_affects?: Affected[];
  trust?: Trust;
  interests?: string[];
  event_id?: string;
};
export type Noticed = { title: string; url: string; publisher: string };
export type Chapter = { start: number; story_id: string | null; title: string };
export type Sections = {
  essentials?: string[];
  work?: string[];
  noticed?: Noticed[];
  trend?: { title: string; text: string; story_ids?: string[] };
  audio?: { url: string; duration: number; chapters: Chapter[] };
};
export type LogRow = {
  title: string; outlets: number; sources: string[]; score: number; techmeme: boolean; hn_points: number;
  momentum: number; routine: boolean; decision: string; reason: string; outcome: string;
};
export type EvalRow = {
  system: string; stories: number; reference_covered: string; minor_picks: number; claims_supported: string;
  duplicates: number; calls: number; tokens: number; seconds: number;
};
export type RunLog = {
  collected?: number; feeds_ok?: number; feeds_failed?: string[]; events?: number; candidates?: LogRow[];
  published?: number; held?: number; checker_issues_caught?: number; minutes?: number; stopped?: string;
  usage?: Record<string, { calls: number; tokens: number }>;
  evaluation?: { systems: EvalRow[]; ablation: Record<string, number>; reference_events: string[] };
};
export type Edition = {
  id: string;
  kind: "daily" | "weekly";
  date: string;
  title: string;
  story_ids: string[];
  trend?: string;
  demo: boolean;
  sections?: Sections;
  day_line?: string;
  career_signal?: string;
  log?: RunLog;
};
export type Brief = { edition: Edition; stories: Story[] };
export type Reader = { email: string; role: string; field: string; interests: string[]; frequency: string };
