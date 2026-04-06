"""
news_fetcher.py — Stage 1 of the pipeline.

Fetches articles from three sources:
  1. NewsAPI      → category headlines (technology, health, business, science)
  2. GNews        → backup / additional articles
  3. RSS Feeds    → BBC, TechCrunch, The Hindu, WHO, ScienceDaily

Returns a flat list of Article objects, deduplicated by title.
"""
import logging
import feedparser
import requests
from datetime import datetime
from bs4 import BeautifulSoup

from .config import cfg
from .models import Article

log = logging.getLogger(__name__)

# ── Category → emoji mapping ──────────────────────────────────────────────────
CATEGORY_EMOJI = {
    "technology": "💻", "tech": "💻",
    "health":     "🏥",
    "business":   "📈",
    "science":    "🔬",
    "general":    "🌍", "world": "🌍",
    "india":      "🇮🇳",
}

# ── NewsAPI category → RSS feed bucket mapping ─────────────────────────────────
NEWSAPI_TO_RSS_BUCKET = {
    "technology": "Tech",
    "health":     "Health",
    "business":   "Business",
    "science":    "Science",
    "general":    "World",
}


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _clean_html(raw: str) -> str:
    """Strip HTML tags and collapse whitespace."""
    if not raw:
        return ""
    soup = BeautifulSoup(markup=raw, features="html.parser")
    return " ".join(soup.get_text().split())[:2000]  # Cap at 2000 chars


def _deduplicate(articles: list[Article]) -> list[Article]:
    """Remove articles with duplicate titles (case-insensitive)."""
    seen, unique = set(), []
    for a in articles:
        key = a.title.lower().strip()
        if key not in seen:
            seen.add(key)
            unique.append(a)
    return unique


# ─────────────────────────────────────────────────────────────────────────────
# Source 1: NewsAPI
# ─────────────────────────────────────────────────────────────────────────────

def fetch_from_newsapi(category: str, page_size: int = 10) -> list[Article]:
    """Fetch top headlines from NewsAPI for a given category."""
    try:
        url = "https://newsapi.org/v2/top-headlines"
        params = {
            "apiKey":   cfg.news_api_key,
            "category": category,
            "language": "en",
            "pageSize": page_size,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        articles = []
        for item in data.get("articles", []):
            if item.get("title") in ("[Removed]", None):
                continue
            articles.append(Article(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=_clean_html(
                    item.get("content") or item.get("description") or ""
                ),
                source=item.get("source", {}).get("name", "NewsAPI"),
                category=NEWSAPI_TO_RSS_BUCKET.get(category, "World"),
                published_at=item.get("publishedAt", ""),
                description=_clean_html(item.get("description", "")),
            ))
        log.info(f"NewsAPI [{category}]: {len(articles)} articles")
        return articles

    except Exception as e:
        log.warning(f"NewsAPI [{category}] failed: {e}")
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Source 2: GNews
# ─────────────────────────────────────────────────────────────────────────────

def fetch_from_gnews(topic: str, max_articles: int = 5) -> list[Article]:
    """Fetch articles from GNews API as a backup / supplement."""
    if not cfg.gnews_api_key:
        return []
    try:
        url = "https://gnews.io/api/v4/top-headlines"
        params = {
            "token":    cfg.gnews_api_key,
            "topic":    topic,
            "lang":     "en",
            "max":      max_articles,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        articles = []
        for item in data.get("articles", []):
            articles.append(Article(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=_clean_html(item.get("content", "")),
                source=item.get("source", {}).get("name", "GNews"),
                category=topic.capitalize(),
                published_at=item.get("publishedAt", ""),
                description=_clean_html(item.get("description", "")),
            ))
        log.info(f"GNews [{topic}]: {len(articles)} articles")
        return articles

    except Exception as e:
        log.warning(f"GNews [{topic}] failed: {e}")
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Source 3: RSS Feeds
# ─────────────────────────────────────────────────────────────────────────────

def fetch_from_rss(feed_url: str, category: str, max_items: int = 5) -> list[Article]:
    """Parse a single RSS feed and return Article objects."""
    try:
        feed = feedparser.parse(feed_url)
        articles = []
        for entry in feed.entries[:max_items]:
            content = _clean_html(
                entry.get("summary") or
                entry.get("description") or
                entry.get("content", [{}])[0].get("value", "")
            )
            articles.append(Article(
                title=entry.get("title", "").strip(),
                url=entry.get("link", ""),
                content=content,
                source=feed.feed.get("title", feed_url),
                category=category,
                published_at=entry.get("published", ""),
                description=content[:300],
            ))
        log.info(f"RSS [{category} / {feed_url[:40]}...]: {len(articles)} articles")
        return articles

    except Exception as e:
        log.warning(f"RSS [{feed_url}] failed: {e}")
        return []


def fetch_all_rss() -> list[Article]:
    """Fetch from all configured RSS feeds."""
    all_articles = []
    for category, urls in cfg.rss_feeds.items():
        for url in urls:
            all_articles.extend(fetch_from_rss(url, category))
    return all_articles


# ─────────────────────────────────────────────────────────────────────────────
# India-specific news (local focus)
# ─────────────────────────────────────────────────────────────────────────────

def fetch_india_news() -> list[Article]:
    """Fetch India-specific headlines from NewsAPI."""
    try:
        url = "https://newsapi.org/v2/top-headlines"
        params = {
            "apiKey":   cfg.news_api_key,
            "country":  cfg.local_country,   # "in" for India
            "pageSize": 8,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        articles = []
        for item in data.get("articles", []):
            if item.get("title") in ("[Removed]", None):
                continue
            articles.append(Article(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=_clean_html(
                    item.get("content") or item.get("description") or ""
                ),
                source=item.get("source", {}).get("name", "NewsAPI India"),
                category="India",
                published_at=item.get("publishedAt", ""),
                description=_clean_html(item.get("description", "")),
            ))
        log.info(f"India news: {len(articles)} articles")
        return articles

    except Exception as e:
        log.warning(f"India news fetch failed: {e}")
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────────────────────

def fetch_all_news() -> dict[str, list[Article]]:
    """
    Fetch from all sources and return articles grouped by category.

    Returns:
        {
          "Tech":    [Article, ...],
          "Health":  [Article, ...],
          "World":   [Article, ...],
          "India":   [Article, ...],
          "Science": [Article, ...],
          "Business":[Article, ...],
        }
    """
    all_articles: list[Article] = []

    # NewsAPI categories
    for cat in cfg.news_categories:
        all_articles.extend(fetch_from_newsapi(cat))

    # GNews backup for key topics
    for topic in ["technology", "health", "science"]:
        all_articles.extend(fetch_from_gnews(topic, max_articles=3))

    # RSS feeds (structured by category in config)
    all_articles.extend(fetch_all_rss())

    # India-specific
    all_articles.extend(fetch_india_news())

    # Deduplicate across all sources
    all_articles = _deduplicate(all_articles)

    # Group by category
    grouped: dict[str, list[Article]] = {}
    for article in all_articles:
        cat = article.category
        grouped.setdefault(cat, []).append(article)

    # Trim each category to configured limit
    for cat in grouped:
        grouped[cat] = grouped[cat][: cfg.articles_per_category * 2]

    total = sum(len(v) for v in grouped.values())
    log.info(f"Total articles after dedup: {total} across {len(grouped)} categories")
    return grouped
