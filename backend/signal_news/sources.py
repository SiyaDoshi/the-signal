"""The source registry: where The Signal looks, and how much each source counts.

kind
  press      independent tech and business journalism (counts toward coverage)
  primary    first-party announcements (company, lab, project). Confirms its own news.
  eng        company engineering blogs. Primary, but rarely industry news on its own.
  security   security journalism and advisories
  regional   strong regional tech press outside the US
  signal     curated importance signals (Techmeme, Lobsters, Simon Willison)

tier 1 = widely trusted general tech/business press, 2 = specialist outlets.
paywalled sources still count as coverage, but their articles are never fetched.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Feed:
    name: str
    url: str
    kind: str
    tier: int = 2
    paywalled: bool = False
    interests: tuple[str, ...] = ()


FEEDS: list[Feed] = [
    # Independent press, tier 1
    Feed("TechCrunch", "https://techcrunch.com/feed/", "press", 1),
    Feed("The Verge", "https://www.theverge.com/rss/index.xml", "press", 1),
    Feed("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "press", 1),
    Feed("Wired", "https://www.wired.com/feed/rss", "press", 1),
    Feed("MIT Technology Review", "https://www.technologyreview.com/feed/", "press", 1),
    Feed("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml", "press", 1),
    Feed("The Guardian Technology", "https://www.theguardian.com/uk/technology/rss", "press", 1),
    Feed("CNBC Technology", "https://www.cnbc.com/id/19854910/device/rss/rss.html", "press", 1),
    Feed("The New York Times Technology", "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml", "press", 1, paywalled=True),
    Feed("Bloomberg Technology", "https://feeds.bloomberg.com/technology/news.rss", "press", 1, paywalled=True),
    Feed("The Register", "https://www.theregister.com/headlines.atom", "press", 1),
    Feed("404 Media", "https://www.404media.co/rss/", "press", 1),
    # Specialist press, tier 2
    Feed("VentureBeat", "https://venturebeat.com/feed/", "press", 2, interests=("ai-models", "ai-infra")),
    Feed("SiliconANGLE", "https://siliconangle.com/feed/", "press", 2, interests=("cloud", "ai-infra")),
    Feed("GeekWire", "https://www.geekwire.com/feed/", "press", 2),
    Feed("The New Stack", "https://thenewstack.io/feed/", "press", 2, interests=("dev-tools", "cloud", "open-source")),
    Feed("InfoQ", "https://feed.infoq.com/", "press", 2, interests=("dev-tools", "cloud")),
    Feed("Tom's Hardware", "https://www.tomshardware.com/feeds/all", "press", 2, interests=("hardware", "ai-infra")),
    Feed("Crunchbase News", "https://news.crunchbase.com/feed/", "press", 2, interests=("startups",)),
    Feed("Rest of World", "https://restofworld.org/feed/latest", "press", 2),
    Feed("The Pragmatic Engineer", "https://newsletter.pragmaticengineer.com/feed", "press", 2, paywalled=True, interests=("careers", "dev-tools")),
    # Security
    Feed("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "security", 2, interests=("security",)),
    Feed("Krebs on Security", "https://krebsonsecurity.com/feed/", "security", 1, interests=("security",)),
    Feed("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "security", 2, interests=("security",)),
    Feed("SecurityWeek", "https://www.securityweek.com/feed/", "security", 2, interests=("security",)),
    # Regional tech press
    Feed("Inc42", "https://inc42.com/feed/", "regional", 2, interests=("startups",)),
    Feed("Entrackr", "https://entrackr.com/feed/", "regional", 2, interests=("startups",)),
    Feed("MediaNama", "https://www.medianama.com/feed/", "regional", 2, interests=("policy",)),
    Feed("TechNode", "https://technode.com/feed/", "regional", 2),
    # First-party announcements
    Feed("OpenAI", "https://openai.com/news/rss.xml", "primary", interests=("ai-models",)),
    Feed("Google", "https://blog.google/rss/", "primary", interests=("big-tech",)),
    Feed("Google DeepMind", "https://deepmind.google/blog/rss.xml", "primary", interests=("ai-models",)),
    Feed("Microsoft", "https://blogs.microsoft.com/feed/", "primary", interests=("big-tech",)),
    Feed("Meta", "https://about.fb.com/feed/", "primary", interests=("big-tech",)),
    Feed("Apple Newsroom", "https://www.apple.com/newsroom/rss-feed.rss", "primary", interests=("big-tech", "hardware")),
    Feed("NVIDIA Newsroom", "https://nvidianews.nvidia.com/releases.xml", "primary", interests=("ai-infra", "hardware")),
    Feed("AWS News Blog", "https://aws.amazon.com/blogs/aws/feed/", "primary", interests=("cloud",)),
    Feed("GitHub Blog", "https://github.blog/feed/", "primary", interests=("dev-tools", "open-source")),
    Feed("Hugging Face", "https://huggingface.co/blog/feed.xml", "primary", interests=("ai-models", "open-source")),
    Feed("EFF", "https://www.eff.org/rss/updates.xml", "primary", interests=("policy",)),
    # Engineering blogs
    Feed("Cloudflare", "https://blog.cloudflare.com/rss/", "eng", interests=("cloud", "security")),
    Feed("Netflix Tech Blog", "https://netflixtechblog.com/feed", "eng", interests=("dev-tools", "cloud")),
    Feed("Uber Engineering", "https://www.uber.com/blog/engineering/rss/", "eng", interests=("dev-tools",)),
    Feed("Meta Engineering", "https://engineering.fb.com/feed/", "eng", interests=("dev-tools", "ai-infra")),
    Feed("Stripe", "https://stripe.com/blog/feed.rss", "eng", interests=("dev-tools",)),
    Feed("Spotify Engineering", "https://engineering.atspotify.com/feed/", "eng", interests=("dev-tools",)),
    Feed("Dropbox Tech", "https://dropbox.tech/feed", "eng", interests=("dev-tools",)),
    # Curated importance signals
    Feed("Techmeme", "https://www.techmeme.com/feed.xml", "signal", 1),
    Feed("Lobsters", "https://lobste.rs/hottest.rss", "signal", 2, interests=("dev-tools", "open-source")),
    Feed("Simon Willison", "https://simonwillison.net/atom/everything/", "signal", 2, interests=("ai-models",)),
]

HACKER_NEWS = "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=60"

INTERESTS: dict[str, str] = {
    "ai-models": "AI models and labs",
    "ai-infra": "AI infrastructure and chips",
    "dev-tools": "Developer tools and practices",
    "cloud": "Cloud and infrastructure",
    "security": "Security and privacy",
    "open-source": "Open source",
    "big-tech": "Big Tech strategy",
    "startups": "Startups and funding",
    "policy": "Policy and regulation",
    "careers": "Careers, hiring and layoffs",
    "hardware": "Devices and hardware",
    "research": "Research breakthroughs",
}

ROLES: dict[str, str] = {
    "engineer": "Software engineer",
    "ai": "AI/ML engineer or researcher",
    "data": "Data professional",
    "product": "Product or design",
    "founder": "Founder or business",
    "student": "Student",
    "other": "Other",
}

COUNTS_AS_COVERAGE = {"press", "security", "regional"}
