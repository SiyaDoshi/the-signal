import os
from dataclasses import dataclass, field

def env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()

@dataclass(frozen=True)
class Settings:
    supabase_url: str = field(default_factory=lambda: env("SUPABASE_URL").rstrip("/"))
    service_key: str = field(default_factory=lambda: env("SUPABASE_SECRET_KEY"))
    provider: str = field(default_factory=lambda: env("AI_PROVIDER", "groq"))
    groq_key: str = field(default_factory=lambda: env("GROQ_API_KEY"))
    groq_model: str = field(default_factory=lambda: env("GROQ_MODEL", "openai/gpt-oss-120b"))
    gemini_key: str = field(default_factory=lambda: env("GEMINI_API_KEY"))
    gemini_model: str = field(default_factory=lambda: env("GEMINI_MODEL"))
    embedding_model: str = field(default_factory=lambda: env("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"))
    resend_key: str = field(default_factory=lambda: env("RESEND_API_KEY"))
    sender: str = field(default_factory=lambda: env("NEWSLETTER_FROM"))
    public_site: str = field(default_factory=lambda: env("PUBLIC_SITE_URL").rstrip("/"))
    subscription_secret: str = field(default_factory=lambda: env("SUBSCRIPTION_SECRET"))
    subscriptions_enabled: bool = field(default_factory=lambda: env("SUBSCRIPTIONS_OPEN", "false").lower() == "true")
    cors: tuple[str, ...] = field(default_factory=lambda: tuple(x.strip() for x in env("CORS_ORIGINS", "http://localhost:3000").split(",") if x.strip()))
    demo: bool = field(default_factory=lambda: env("DEMO_MODE", "true").lower() == "true")
    max_stories: int = field(default_factory=lambda: min(12, max(1, int(env("MAX_STORIES", "5")))))
