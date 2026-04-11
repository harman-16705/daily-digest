"""
email_template.py — Stage 4: HTML email builder.

Takes DigestOutput → returns a complete, dark-themed HTML email string.
Designed to render correctly in Gmail, Outlook, Apple Mail.
"""
import urllib.parse
from datetime import datetime
from typing import Optional
from .models import DigestOutput, CategorySummary


# ── Section Color Map ──────────────────────────────────────────────────────────
SECTION_COLORS = {
    "⚡ Tech Today": "#0ea5e9",
    "Tech Today": "#0ea5e9",
    "Tech": "#0ea5e9",
    "Technology": "#0ea5e9",
    "🌍 World News": "#22c55e",
    "World News": "#22c55e",
    "World": "#22c55e",
    "🏆 Sports": "#f59e0b",
    "Sports": "#f59e0b",
    "🌿 Lifestyle": "#a78bfa",
    "Lifestyle": "#a78bfa",
    "🎬 Entertainment": "#f472b6",
    "Entertainment": "#f472b6",
    "🇮🇳 India Focus": "#fb923c",
    "India Focus": "#fb923c",
    "India": "#fb923c",
    "📈 Business & Economy": "#64748b",
    "Business & Economy": "#64748b",
    "Business": "#64748b",
    "🏥 Health & Science": "#2dd4bf",
    "Health & Science": "#2dd4bf",
    "Health": "#2dd4bf",
    "Science": "#2dd4bf",
    "⚠️ Fact Check": "#ef4444",
    "Fact Check": "#ef4444",
    "📰 RSS Highlights": "#94a3b8",
    "RSS Highlights": "#94a3b8",
    "General": "#94a3b8",
}


# ── Badge Styles ──────────────────────────────────────────────────────────────
BADGE_STYLES = {
    "Breaking": {"bg": "#fef2f2", "color": "#dc2626", "border": "#fecaca"},
    "Trending": {"bg": "#f0fdf4", "color": "#16a34a", "border": "#bbf7d0"},
    "Dev Pick": {"bg": "#eff6ff", "color": "#2563eb", "border": "#bfdbfe"},
    "Historic": {"bg": "#f0fdf4", "color": "#16a34a", "border": "#bbf7d0"},
    "Major": {"bg": "#eff6ff", "color": "#2563eb", "border": "#bfdbfe"},
    "FALSE": {"bg": "#fef2f2", "color": "#dc2626", "border": "#fecaca"},
    "MISLEADING": {"bg": "#fff7ed", "color": "#ea580c", "border": "#fed7aa"},
}


def _get_section_color(label: str) -> str:
    """Get the accent color for a section label."""
    return SECTION_COLORS.get(label, "#94a3b8")


def _get_intro(digest: DigestOutput) -> str:
    """Get the intro/greeting text from digest."""
    # Try to get intro field if it exists, otherwise use world_summary
    if hasattr(digest, 'intro') and digest.intro:
        return digest.intro
    return digest.world_summary or "Welcome to your Daily Intelligence Digest."


def _count_total_articles(digest: DigestOutput) -> int:
    """Count total articles across all categories."""
    if hasattr(digest, 'total_articles') and digest.total_articles:
        return digest.total_articles
    return sum(getattr(cat, 'articles_used', len(getattr(cat, 'bullets', []))) for cat in digest.categories)


def _build_header(digest: DigestOutput) -> str:
    """Build the email header with title, date, and stats."""
    date_str = digest.date or datetime.now().strftime("%A, %d %B %Y")
    num_sections = len(digest.categories)
    total_articles = _count_total_articles(digest)

    # Build colored dots for stats row
    dots_html = ""
    for cat in digest.categories:
        color = _get_section_color(cat.category)
        dots_html += f'<span style="display:inline-block;width:8px;height:8px;background:{color};border-radius:50%;margin-right:6px;"></span>'

    return f"""
    <div style="text-align:center;padding:32px 24px 24px;">
        <span style="display:inline-block;padding:6px 16px;border:1px solid #334155;border-radius:20px;font-size:10px;color:#94a3b8;text-transform:uppercase;letter-spacing:2px;font-weight:600;margin-bottom:16px;">Daily Intelligence Digest</span>
        <h1 style="color:#ffffff;font-size:28px;font-weight:800;margin:0 0 8px;line-height:1.2;">Your World, Simplified</h1>
        <p style="color:#64748b;font-size:13px;margin:0 0 16px;">{date_str} · {num_sections} sections · {total_articles} articles analysed</p>
        <div style="text-align:center;">{dots_html}</div>
    </div>
    """


def _build_intro_strip(digest: DigestOutput) -> str:
    """Build the intro strip with greeting."""
    intro = _get_intro(digest)
    return f"""
    <div style="background:#0f172a;padding:20px 32px;border-bottom:1px solid #1e293b;">
        <p style="color:#94a3b8;font-size:14px;font-style:italic;margin:0;line-height:1.6;">{intro}</p>
    </div>
    """


def _build_table_of_contents(digest: DigestOutput) -> str:
    """Build the table of contents with colored chip tags."""
    chips_html = ""
    for cat in digest.categories:
        color = _get_section_color(cat.category)
        label = cat.category
        chips_html += f"""
        <span style="display:inline-block;padding:4px 12px;border:1px solid {color};border-radius:20px;font-size:11px;color:{color};font-weight:500;margin:4px 6px 4px 0;white-space:nowrap;">{label}</span>
        """

    return f"""
    <div style="padding:20px 32px;border-bottom:1px solid #1e293b;">
        <div style="text-align:left;">{chips_html}</div>
    </div>
    """


def _build_section_header(label: str, count: int, color: str) -> str:
    """Build a section header with colored bar and article count badge."""
    header_bg = color + "1a"  # 10% opacity
    return f"""
    <div style="display:flex;align-items:center;justify-content:space-between;padding:14px 20px;background:{header_bg};border-bottom:1px solid #1e293b;">
        <div style="display:flex;align-items:center;gap:12px;">
            <div style="width:3px;height:20px;background:{color};border-radius:2px;"></div>
            <span style="color:#e2e8f0;font-size:14px;font-weight:700;">{label}</span>
        </div>
        <span style="padding:2px 10px;background:#334155;border:1px solid #475569;border-radius:12px;font-size:10px;color:#94a3b8;font-weight:500;">{count} stories</span>
    </div>
    """


def _parse_bullet_point(bullet_text: str) -> tuple:
    """Parse a bullet point into headline and summary.

    Expected format: "Headline Here — Summary sentence here."
    Returns: (headline, summary)
    """
    bullet_text = bullet_text.strip()
    if " — " in bullet_text:
        parts = bullet_text.split(" — ", 1)
        return parts[0].strip(), parts[1].strip()
    # If no separator, treat entire text as headline
    return bullet_text, ""


def _build_read_more_link(headline: str, section_color: str) -> str:
    """Build a Google News search link for the article."""
    if not headline:
        url = "https://news.google.com/topstories"
    else:
        base = "https://news.google.com/search?q="
        query = urllib.parse.quote(headline)
        url = base + query

    return f'<a href="{url}" style="display:inline-flex;align-items:center;gap:4px;font-size:11px;color:{section_color};text-decoration:none;"><span>Read more on Google News</span><span>&rarr;</span></a>'


def _build_fact_check_link(claim: str) -> str:
    """Build a Google fact-check search link."""
    base = "https://www.google.com/search?q=fact+check+"
    query = urllib.parse.quote(claim)
    url = base + query
    return f'<a href="{url}" style="color:#dc2626;font-size:11px;text-decoration:none;">Verify this claim on Google &rarr;</a>'


def _get_first_item_badge(label: str) -> Optional[str]:
    """Get the badge for the first item in a section."""
    if "Tech" in label or label == "Technology":
        return "Dev Pick"
    elif "World" in label:
        return "Breaking"
    elif "Fact Check" in label:
        return None
    else:
        return "Trending"


def _build_news_item(bullet: str, index: int, section_label: str, section_color: str, is_first: bool) -> str:
    """Build a single news item with number, headline, summary, and link."""
    headline, summary = _parse_bullet_point(bullet)

    # Build badge for first item
    badge_html = ""
    if is_first:
        badge_type = _get_first_item_badge(section_label)
        if badge_type and badge_type in BADGE_STYLES:
            bs = BADGE_STYLES[badge_type]
            badge_html = f'<span style="display:inline-block;padding:2px 8px;background:{bs["bg"]};color:{bs["color"]};border:1px solid {bs["border"]};border-radius:6px;font-size:9px;font-weight:600;margin-left:8px;white-space:nowrap;">{badge_type}</span>'

    read_more_link = _build_read_more_link(headline, section_color)
    num_str = f"{index:02d}"

    return f"""
    <div style="display:flex;gap:12px;margin-bottom:16px;align-items:flex-start;">
        <span style="color:#6b7280;font-size:13px;font-weight:700;min-width:24px;text-align:right;">{num_str}</span>
        <div style="flex:1;min-width:0;">
            <div style="display:flex;align-items:flex-start;gap:8px;flex-wrap:wrap;">
                <span style="color:#e2e8f0;font-size:13px;font-weight:700;line-height:1.4;">{headline}</span>
                {badge_html}
            </div>
            {f'<p style="color:#94a3b8;font-size:11.5px;margin:6px 0 8px;line-height:1.5;">{summary}</p>' if summary else ''}
            <div style="margin-top:8px;">{read_more_link}</div>
        </div>
    </div>
    """


def _build_fact_check_item(bullet: str, index: int) -> str:
    """Build a fact check warning card."""
    claim, explanation = _parse_bullet_point(bullet)

    # Determine if FALSE or MISLEADING based on content
    badge_type = "FALSE"
    if "misleading" in explanation.lower() or "misleading" in claim.lower():
        badge_type = "MISLEADING"

    bs = BADGE_STYLES.get(badge_type, BADGE_STYLES["FALSE"])
    num_str = f"{index:02d}"
    verify_link = _build_fact_check_link(claim)

    return f"""
    <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:8px;padding:16px;margin-bottom:12px;">
        <div style="display:flex;gap:12px;align-items:flex-start;">
            <span style="color:#6b7280;font-size:13px;font-weight:700;min-width:24px;text-align:right;">{num_str}</span>
            <div style="flex:1;min-width:0;">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
                    <span style="display:inline-block;padding:2px 8px;background:{bs["bg"]};color:{bs["color"]};border:1px solid {bs["border"]};border-radius:6px;font-size:9px;font-weight:700;">{badge_type}</span>
                </div>
                <p style="color:#1e293b;font-size:13px;font-weight:700;margin:0 0 8px;line-height:1.4;">{claim}</p>
                <p style="color:#64748b;font-size:11.5px;margin:0 0 8px;line-height:1.5;">{explanation}</p>
                <div style="margin-top:8px;">{verify_link}</div>
            </div>
        </div>
    </div>
    """


def _build_key_takeaway(takeaway_text: str, section_color: str) -> str:
    """Build the key takeaway callout block."""
    return f"""
    <div style="border-left:3px solid {section_color};background:#0f172a;padding:14px 16px;border-radius:0 8px 8px 0;margin-top:16px;">
        <p style="color:#94a3b8;font-size:12px;font-style:italic;margin:0;line-height:1.6;">💡 {takeaway_text}</p>
    </div>
    """


def _build_section(cat: CategorySummary) -> str:
    """Build a complete news section."""
    color = _get_section_color(cat.category)
    section_label = cat.category

    # Check if this is a Fact Check section
    is_fact_check = "Fact Check" in section_label

    # Parse bullets and check for key takeaway
    bullets = cat.bullets if hasattr(cat, 'bullets') else []
    key_takeaway = None

    # Check if last bullet is a key takeaway
    if bullets and bullets[-1].strip().startswith("💡"):
        key_takeaway = bullets[-1].strip()[1:].strip()  # Remove the 💡
        bullets = bullets[:-1]

    # Build news items
    items_html = ""
    for i, bullet in enumerate(bullets, 1):
        is_first = (i == 1)
        if is_fact_check:
            items_html += _build_fact_check_item(bullet, i)
        else:
            items_html += _build_news_item(bullet, i, section_label, color, is_first)

    # Add key takeaway if present
    if key_takeaway:
        items_html += _build_key_takeaway(key_takeaway, color)

    return f"""
    <div style="background:#1e293b;border:1px solid {color}20;border-radius:12px;overflow:hidden;margin-bottom:28px;">
        {_build_section_header(section_label, len(bullets), color)}
        <div style="padding:20px;">{items_html}</div>
    </div>
    """


def _build_footer() -> str:
    """Build the email footer."""
    return f"""
    <div style="background:#0f172a;padding:28px 32px;text-align:center;border-top:1px solid #1e293b;">
        <p style="color:#64748b;font-size:12px;margin:0 0 8px;line-height:1.6;">You're receiving this because you set up Daily Digest.</p>
        <p style="color:#64748b;font-size:12px;margin:0 0 16px;line-height:1.6;">Built with LangChain + Claude · Delivered at 7:30 AM IST daily</p>
        <p style="color:#475569;font-size:10px;margin:0;line-height:1.5;">To unsubscribe, modify your .env config.</p>
    </div>
    """


# ─────────────────────────────────────────────────────────────────────────────
# Main builder functions
# ─────────────────────────────────────────────────────────────────────────────

def build_html_email(digest: DigestOutput) -> str:
    """
    Assembles the full HTML email from a DigestOutput object.

    Returns a complete HTML string ready to send via Resend API.
    """
    sections_html = "".join(_build_section(cat) for cat in digest.categories)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Daily Intelligence Digest — {digest.date or datetime.now().strftime('%A, %d %B %Y')}</title>
</head>
<body style="margin:0;padding:0;background:#0a0f1e;font-family:'Segoe UI',Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0a0f1e;padding:32px 16px;">
    <tr>
      <td align="center">
        <table width="100%" max-width="620px" cellpadding="0" cellspacing="0" style="max-width:620px;background:#0f172a;border-radius:16px;overflow:hidden;">
          {_build_header(digest)}
          {_build_intro_strip(digest)}
          {_build_table_of_contents(digest)}
          <div style="padding:32px;">{sections_html}</div>
          {_build_footer()}
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    return html


def build_plain_text_email(digest: DigestOutput) -> str:
    """
    Plain-text fallback for email clients that don't render HTML.
    """
    lines = [
        "=" * 60,
        "  DAILY INTELLIGENCE DIGEST",
        "=" * 60,
        "",
        f"  {digest.date or datetime.now().strftime('%A, %d %B %Y')}",
        "",
        "-" * 60,
        "",
        f"  {_get_intro(digest)}",
        "",
        "=" * 60,
    ]

    for cat in digest.categories:
        lines += [
            "",
            f"  {cat.category.upper()}",
            "-" * 40,
            f"  {cat.headline}",
            "",
        ]
        for i, bullet in enumerate(cat.bullets, 1):
            lines.append(f"  {i:02d}. {bullet}")
        lines.append("")

    lines += [
        "=" * 60,
        f"  Generated from {_count_total_articles(digest)} articles",
        "  Built with LangChain + Claude",
        "  Delivered at 7:30 AM IST daily",
        "",
    ]

    return "\n".join(lines)
