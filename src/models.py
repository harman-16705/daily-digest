"""
models.py — Shared Pydantic data models used across the pipeline.
Defines the shape of data at each stage of the pipeline.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class Article(BaseModel):
    """Raw article fetched from any source."""
    title: str
    url: str
    content: str                        # Full or truncated body text
    source: str                         # e.g. "BBC News", "TechCrunch"
    category: str                       # e.g. "Tech", "Health"
    published_at: Optional[str] = None  # ISO string or human-readable
    description: Optional[str] = None  # Short description / excerpt


class BulletPoint(BaseModel):
    """A single bullet point in a summary."""
    text: str = Field(description="One clear, simple sentence about the news")
    importance: str = Field(description="high | medium | low")


class CategorySummary(BaseModel):
    """LangChain pipeline output for one news category."""
    category: str
    emoji: str
    headline: str          = Field(description="One powerful sentence describing the day's theme")
    bullets: list[str]     = Field(description="3-5 bullet points in simple English")
    why_it_matters: str    = Field(description="One line connecting this to what you care about")
    articles_used: int     = 0
    generated_at: str      = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M IST"))


class DigestOutput(BaseModel):
    """Final output of the full pipeline — everything needed to build the email."""
    date: str = Field(default_factory=lambda: datetime.now().strftime("%A, %d %B %Y"))
    world_summary: str     = ""   # One-paragraph overview of the entire day
    categories: list[CategorySummary] = []
    total_articles: int    = 0
    generation_time_sec: float = 0.0
