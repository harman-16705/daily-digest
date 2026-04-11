"""
config.py — Centralised environment variable loader & validator
All other modules import from here. Never read os.environ directly elsewhere.
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Missing required environment variable: {key}\n"
            f"Copy .env.example → .env and fill in your API keys."
        )
    return value


@dataclass(frozen=True)
class Config:
    # API Keys
    anthropic_api_key: str = field(default_factory=lambda: _require("ANTHROPIC_API_KEY"))
    news_api_key: str = field(default_factory=lambda: _require("NEWS_API_KEY"))
    gnews_api_key: str = field(default_factory=lambda: os.getenv("GNEWS_API_KEY", ""))
    resend_api_key: str = field(default_factory=lambda: _require("RESEND_API_KEY"))

    # Email
    from_email: str = field(default_factory=lambda: os.getenv("DIGEST_FROM_EMAIL", "digest@yourdomain.com"))
    to_email: str = field(default_factory=lambda: _require("DIGEST_TO_EMAIL"))
    subject: str = field(default_factory=lambda: os.getenv("DIGEST_SUBJECT", "Your Daily Intelligence Briefing"))

    # Settings
    local_country: str = field(default_factory=lambda: os.getenv("LOCAL_COUNTRY", "in"))
    news_categories: list = field(default_factory=lambda: os.getenv(
        "NEWS_CATEGORIES", "technology,health,business,science,general"
    ).split(","))
    claude_model: str = field(default_factory=lambda: os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001"))
    articles_per_category: int = field(default_factory=lambda: int(os.getenv("ARTICLES_PER_CATEGORY", "5")))

    # RSS Feeds (curated defaults — add/remove freely)
    rss_feeds: dict = field(default_factory=lambda: {
        "World":   ["http://feeds.bbci.co.uk/news/world/rss.xml",
                    "https://feeds.reuters.com/reuters/topNews"],
        "Tech":    ["https://techcrunch.com/feed/",
                    "https://www.theverge.com/rss/index.xml",
                    "https://feeds.arstechnica.com/arstechnica/index"],
        "India":   ["https://www.thehindu.com/news/national/feeder/default.rss",
                    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms"],
        "Health":  ["https://www.who.int/rss-feeds/news-releases-en.xml"],
        "Science": ["https://www.sciencedaily.com/rss/top/science.xml"],
    })


# Singleton — import this everywhere
cfg = Config()
