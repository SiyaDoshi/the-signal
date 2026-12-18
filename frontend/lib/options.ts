export const INTERESTS: Record<string, string> = {
  "ai-models": "AI models and labs",
  "ai-infra": "AI infrastructure and chips",
  "dev-tools": "Developer tools and practices",
  cloud: "Cloud and infrastructure",
  security: "Security and privacy",
  "open-source": "Open source",
  "big-tech": "Big Tech strategy",
  startups: "Startups and funding",
  policy: "Policy and regulation",
  careers: "Careers, hiring and layoffs",
  hardware: "Devices and hardware",
  research: "Research breakthroughs",
};
export const ROLES: Record<string, string> = {
  engineer: "Software engineer",
  ai: "AI/ML engineer or researcher",
  data: "Data professional",
  product: "Product or design",
  founder: "Founder or business",
  student: "Student",
  other: "Something else",
};
export const SITE = (process.env.PUBLIC_SITE_URL || "https://the-signal-teal.vercel.app").replace(/\/$/, "");
