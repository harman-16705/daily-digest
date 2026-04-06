"""
summarizer.py — Stage 2 & 3: The full LangChain LCEL pipeline.

Architecture:
  Articles (list)
      │
      ▼
  format_articles_for_prompt()      ← pre-processing
      │
      ▼
  ChatPromptTemplate                ← system + user prompt
      │
      ▼
  ChatGoogleGenerativeAI            ← Gemini 1.5 Flash (free tier)
      │
      ▼
  StrOutputParser                   ← clean string
      │
      ▼
  parse_llm_output()                ← post-processing → CategorySummary
      │
      ▼
  CategorySummary object

The world-summary chain runs separately after all categories are done,
synthesising everything into a single opening paragraph.
"""
import logging
import re
from datetime import datetime

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from .config import cfg
from .models import Article, CategorySummary, DigestOutput

log = logging.getLogger(__name__)

# ── Emoji map ────────────────────────────────────────────────────────────────
CATEGORY_EMOJI = {
    "Tech":     "💻",
    "Technology": "💻",
    "Health":   "🏥",
    "Business": "📈",
    "Science":  "🔬",
    "World":    "🌍",
    "General":  "🌍",
    "India":    "🇮🇳",
}


# ─────────────────────────────────────────────────────────────────────────────
# LLM Setup
# ─────────────────────────────────────────────────────────────────────────────

def get_llm() -> ChatGoogleGenerativeAI:
    """
    Returns a configured Gemini LLM instance.
    Temperature 0.3 → factual but not robotic.
    """
    return ChatGoogleGenerativeAI(
        model=cfg.gemini_model,
        google_api_key=cfg.google_api_key,
        temperature=0.3,
        max_output_tokens=1024,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Prompt Templates
# ─────────────────────────────────────────────────────────────────────────────

CATEGORY_SYSTEM_PROMPT = """You are an intelligent news briefing assistant.
Your job is to read raw news articles and turn them into a clear, simple daily digest.

Rules:
- Write in simple, plain English — like explaining to a smart friend, not a journalist
- No jargon, no media-speak, no fluff
- Be specific: mention actual names, numbers, countries where relevant
- Each bullet point must be ONE clear sentence
- The "why it matters" line should connect to technology, development, or daily life

Output format (follow EXACTLY, no markdown headers):
HEADLINE: <one powerful sentence about the day's theme in this category>
BULLET: <first key update>
BULLET: <second key update>
BULLET: <third key update>
BULLET: <fourth update, if relevant>
BULLET: <fifth update, if relevant>
WHY_IT_MATTERS: <one sentence — why should someone care about this today?>
"""

CATEGORY_USER_PROMPT = """Category: {category}
Date: {date}

Here are today's articles in this category:
{articles_text}

Summarize these articles following the format above.
Focus on the most important and interesting developments.
"""

WORLD_SUMMARY_SYSTEM_PROMPT = """You are writing the opening paragraph of a premium daily news briefing.
This paragraph appears at the very top of the email, before all the section summaries.
It must give the reader an instant sense of what kind of day it was in the world.

Rules:
- Exactly 3-4 sentences
- No bullet points, no lists — flowing prose only
- Simple, direct language
- Connect the biggest stories across categories
- End with a forward-looking sentence (what to watch today)
"""

WORLD_SUMMARY_USER_PROMPT = """Here are today's category summaries:
{all_summaries}

Write the opening world overview paragraph (3-4 sentences, flowing prose).
"""


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Format articles into a clean text block for the prompt
# ─────────────────────────────────────────────────────────────────────────────

def format_articles_for_prompt(articles: list[Article], max_articles: int = 5) -> str:
    """
    Converts Article objects into a numbered text block for the LLM prompt.
    Caps at max_articles to stay within token limits.
    """
    selected = articles[:max_articles]
    lines = []
    for i, article in enumerate(selected, 1):
        body = article.content or article.description or "(No content available)"
        lines.append(
            f"[{i}] {article.title}\n"
            f"    Source: {article.source}\n"
            f"    Content: {body[:600]}\n"   # ~150 tokens per article
        )
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Parse LLM text output → CategorySummary
# ─────────────────────────────────────────────────────────────────────────────

def parse_llm_output(raw: str, category: str, articles_used: int) -> CategorySummary:
    """
    Parses the structured text output from the LLM into a CategorySummary.
    Robust to minor formatting variations.
    """
    headline = ""
    bullets = []
    why_it_matters = ""

    for line in raw.strip().splitlines():
        line = line.strip()
        if line.upper().startswith("HEADLINE:"):
            headline = line.split(":", 1)[1].strip()
        elif line.upper().startswith("BULLET:"):
            bullet = line.split(":", 1)[1].strip()
            if bullet:
                bullets.append(bullet)
        elif line.upper().startswith("WHY_IT_MATTERS:"):
            why_it_matters = line.split(":", 1)[1].strip()

    # Fallbacks if parsing failed
    if not headline:
        headline = f"Today's {category} updates"
    if not bullets:
        # Try to extract any meaningful sentences
        sentences = [s.strip() for s in re.split(r'[.!?]', raw) if len(s.strip()) > 20]
        bullets = sentences[:3] if sentences else ["Updates available — see sources for details."]
    if not why_it_matters:
        why_it_matters = f"Stay informed about {category.lower()} developments that affect your world."

    return CategorySummary(
        category=category,
        emoji=CATEGORY_EMOJI.get(category, "📰"),
        headline=headline,
        bullets=bullets[:5],   # Max 5 bullets
        why_it_matters=why_it_matters,
        articles_used=articles_used,
    )


# ─────────────────────────────────────────────────────────────────────────────
# THE LCEL CHAIN — Category Summarizer
# ─────────────────────────────────────────────────────────────────────────────

def build_category_chain():
    """
    Builds and returns the LCEL chain for summarizing one category.

    Chain structure:
        ChatPromptTemplate | ChatGoogleGenerativeAI | StrOutputParser

    The | (pipe) operator is LangChain Expression Language (LCEL).
    Each component receives the output of the previous one automatically.
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", CATEGORY_SYSTEM_PROMPT),
        ("human",  CATEGORY_USER_PROMPT),
    ])

    llm = get_llm()
    parser = StrOutputParser()

    # THE LCEL PIPELINE — this is the core
    chain = prompt | llm | parser

    return chain


def summarize_category(
    category: str,
    articles: list[Article],
    chain=None
) -> CategorySummary:
    """
    Runs one category through the LCEL chain.
    Reuses the chain if provided (avoid rebuilding for each category).
    """
    if not articles:
        log.warning(f"No articles for category: {category}")
        return CategorySummary(
            category=category,
            emoji=CATEGORY_EMOJI.get(category, "📰"),
            headline=f"No {category} updates available today",
            bullets=["No articles were fetched for this category."],
            why_it_matters="Check your API keys or network connection.",
            articles_used=0,
        )

    if chain is None:
        chain = build_category_chain()

    articles_text = format_articles_for_prompt(articles, max_articles=cfg.articles_per_category)
    articles_used = min(len(articles), cfg.articles_per_category)

    log.info(f"Summarizing [{category}] — {articles_used} articles → LLM...")

    try:
        raw_output = chain.invoke({
            "category":     category,
            "date":         datetime.now().strftime("%A, %d %B %Y"),
            "articles_text": articles_text,
        })
        summary = parse_llm_output(raw_output, category, articles_used)
        log.info(f"[{category}] Done ✓ — {len(summary.bullets)} bullets")
        return summary

    except Exception as e:
        log.error(f"LLM call failed for [{category}]: {e}")
        return CategorySummary(
            category=category,
            emoji=CATEGORY_EMOJI.get(category, "📰"),
            headline=f"{category} summary unavailable",
            bullets=[f"Error generating summary: {str(e)[:100]}"],
            why_it_matters="Please check your GOOGLE_API_KEY and network.",
            articles_used=articles_used,
        )


# ─────────────────────────────────────────────────────────────────────────────
# THE LCEL CHAIN — World Summary (synthesises all categories)
# ─────────────────────────────────────────────────────────────────────────────

def build_world_summary_chain():
    """
    A second LCEL chain that reads all category summaries and
    generates the opening paragraph of the email.

    Chain: ChatPromptTemplate | LLM | StrOutputParser
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", WORLD_SUMMARY_SYSTEM_PROMPT),
        ("human",  WORLD_SUMMARY_USER_PROMPT),
    ])

    llm = get_llm()
    parser = StrOutputParser()

    return prompt | llm | parser


def generate_world_summary(category_summaries: list[CategorySummary]) -> str:
    """
    Synthesises all category headlines into a single opening paragraph.
    """
    if not category_summaries:
        return "Today's digest is ready. Read on for updates across all categories."

    # Build a compact text of all category summaries for the prompt
    all_summaries = "\n\n".join([
        f"{s.emoji} {s.category.upper()}:\n"
        f"  Headline: {s.headline}\n"
        f"  Key points: {' | '.join(s.bullets[:2])}"
        for s in category_summaries
    ])

    chain = build_world_summary_chain()

    try:
        world_summary = chain.invoke({"all_summaries": all_summaries})
        log.info("World summary generated ✓")
        return world_summary.strip()

    except Exception as e:
        log.error(f"World summary failed: {e}")
        return "Your daily intelligence briefing is ready. Read on for the latest across tech, health, business, science, and more."


# ─────────────────────────────────────────────────────────────────────────────
# Full pipeline: all categories in sequence
# ─────────────────────────────────────────────────────────────────────────────

def run_full_summarization_pipeline(
    grouped_articles: dict[str, list[Article]]
) -> tuple[list[CategorySummary], str]:
    """
    Runs the LCEL chain for every category, then generates the world summary.

    Args:
        grouped_articles: Output of news_fetcher.fetch_all_news()

    Returns:
        (list of CategorySummary, world_summary_string)
    """
    # Build chain ONCE — reuse across all categories (saves init overhead)
    chain = build_category_chain()

    summaries: list[CategorySummary] = []

    # Process categories in a preferred display order
    display_order = ["World", "Tech", "Technology", "Health", "Science", "Business", "India", "General"]
    ordered_categories = [c for c in display_order if c in grouped_articles]
    # Add any remaining categories not in the display order
    remaining = [c for c in grouped_articles if c not in ordered_categories]
    ordered_categories.extend(remaining)

    for category in ordered_categories:
        articles = grouped_articles.get(category, [])
        summary = summarize_category(category, articles, chain=chain)
        summaries.append(summary)

    # Generate the world overview paragraph (uses a separate chain)
    world_summary = generate_world_summary(summaries)

    return summaries, world_summary
