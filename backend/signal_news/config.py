"""Runtime settings, read from environment variables. Secrets never live in code."""
import os
from dataclasses import dataclass, field


def env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def env_list(name: str, default: str) -> tuple[str, ...]:
    return tuple(x.strip() for x in env(name, default).split(",") if x.strip())


@dataclass(frozen=True)
class Settings:
    supabase_url: str = field(default_factory=lambda: env("SUPABASE_URL").rstrip("/"))
    service_key: str = field(default_factory=lambda: env("SUPABASE_SECRET_KEY"))
    groq_key: str = field(default_factory=lambda: env("GROQ_API_KEY"))
    gemini_key: str = field(default_factory=lambda: env("GEMINI_API_KEY"))
    embedding_model: str = field(default_factory=lambda: env("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"))
    # Each agent has an ordered list of models. The next one is tried when a model
    # is unavailable or out of quota. Models Groq doesn't list are skipped at start-up.
    scout_models: tuple[str, ...] = field(default_factory=lambda: env_list("SCOUT_MODELS", "openai/gpt-oss-20b,meta-llama/llama-4-scout-17b-16e-instruct"))
    editor_models: tuple[str, ...] = field(default_factory=lambda: env_list("EDITOR_MODELS", "openai/gpt-oss-120b,meta-llama/llama-4-maverick-17b-128e-instruct"))
    reporter_models: tuple[str, ...] = field(default_factory=lambda: env_list("REPORTER_MODELS", "openai/gpt-oss-120b,meta-llama/llama-4-maverick-17b-128e-instruct"))
    # A different model family from the writer, so the checker doesn't share its blind spots.
    checker_models: tuple[str, ...] = field(default_factory=lambda: env_list("CHECKER_MODELS", "qwen/qwen3.8-27b,meta-llama/llama-4-maverick-17b-128e-instruct,meta-llama/llama-4-scout-17b-16e-instruct,openai/gpt-oss-20b"))
    producer_models: tuple[str, ...] = field(default_factory=lambda: env_list("PRODUCER_MODELS", "openai/gpt-oss-20b,meta-llama/llama-4-scout-17b-16e-instruct"))
    judge_models: tuple[str, ...] = field(default_factory=lambda: env_list("JUDGE_MODELS", "qwen/qwen3.8-27b,meta-llama/llama-4-scout-17b-16e-instruct,openai/gpt-oss-20b"))
    tokens_per_minute: int = field(default_factory=lambda: int(env("GROQ_TOKENS_PER_MINUTE", "7000")))
    resend_key: str = field(default_factory=lambda: env("RESEND_API_KEY"))
    sender: str = field(default_factory=lambda: env("NEWSLETTER_FROM"))
    public_site: str = field(default_factory=lambda: env("PUBLIC_SITE_URL", "https://the-signal-teal.vercel.app").rstrip("/"))
    subscription_secret: str = field(default_factory=lambda: env("SUBSCRIPTION_SECRET"))
    voice: str = field(default_factory=lambda: env("SIGNAL_VOICE", "af_heart"))
    max_essentials: int = field(default_factory=lambda: int(env("MAX_ESSENTIALS", "6")))
    max_for_work: int = field(default_factory=lambda: int(env("MAX_FOR_WORK", "6")))
