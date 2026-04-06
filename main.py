"""
main.py — Orchestrator. Runs the full 5-stage pipeline end-to-end.

Pipeline stages:
  1. news_fetcher.fetch_all_news()            → grouped articles dict
  2. summarizer.run_full_summarization_pipeline() → CategorySummary list + world summary
  3. email_template.build_email_html()        → HTML string
  4. email_sender.send_digest_email()         → email delivered ✓

Run locally:
  python main.py               # full run + sends email
  python main.py --preview     # builds email, saves HTML preview, no send
  python main.py --dry-run     # fetches + summarizes, prints to console, no email
"""
import argparse
import logging
import sys
import time
from datetime import datetime

from src.news_fetcher import fetch_all_news
from src.summarizer import run_full_summarization_pipeline
from src.email_template import build_html_email, build_plain_text_email
from src.email_sender import send_digest_email, save_email_preview
from src.models import DigestOutput

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("main")


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline runner
# ─────────────────────────────────────────────────────────────────────────────

def run_pipeline(preview: bool = False, dry_run: bool = False) -> bool:
    """
    Executes the complete Daily Intelligence Digest pipeline.

    Args:
        preview  : Save HTML to file instead of sending email
        dry_run  : Print output to console only, no email or file

    Returns:
        True on success, False on failure.
    """
    start_time = time.time()

    print("\n" + "═" * 56)
    print("  Daily Intelligence Digest — Pipeline Starting")
    print("═" * 56)
    print(f"  {datetime.now().strftime('%A, %d %B %Y  %H:%M IST')}")
    print("═" * 56 + "\n")

    # ── STAGE 1: Fetch News ───────────────────────────────────────────────────
    print("▶ Stage 1/4  Fetching news from all sources...")
    try:
        grouped_articles = fetch_all_news()
        total_articles = sum(len(v) for v in grouped_articles.values())
        print(f"  ✓ {total_articles} articles fetched across {len(grouped_articles)} categories\n")
    except Exception as e:
        log.error(f"News fetch failed: {e}")
        print(f"  ✗ News fetch failed: {e}\n")
        return False

    if total_articles == 0:
        print("  ✗ No articles fetched. Check your API keys.\n")
        return False

    # ── STAGE 2: LangChain Summarization Pipeline ─────────────────────────────
    print("▶ Stage 2/4  Running LangChain LCEL pipeline (Gemini)...")
    try:
        summaries, world_summary = run_full_summarization_pipeline(grouped_articles)
        print(f"  ✓ {len(summaries)} categories summarized\n")
    except Exception as e:
        log.error(f"Summarization failed: {e}")
        print(f"  ✗ Summarization failed: {e}\n")
        return False

    # ── STAGE 3: Build Email HTML ─────────────────────────────────────────────
    print("▶ Stage 3/4  Building email template...")
    generation_time = time.time() - start_time
    digest = DigestOutput(
        date=datetime.now().strftime("%A, %d %B %Y"),
        world_summary=world_summary,
        categories=summaries,
        total_articles=total_articles,
        generation_time_sec=round(generation_time, 1),
    )

    html_content  = build_html_email(digest)
    plain_content = build_plain_text_email(digest)
    print(f"  ✓ Email built ({len(html_content):,} characters)\n")

    # ── Dry run: print to console ─────────────────────────────────────────────
    if dry_run:
        print("═" * 56)
        print("  DRY RUN — Console Output")
        print("═" * 56)
        print(plain_content)
        print("\n  (no email sent)")
        return True

    # ── Preview: save HTML file ───────────────────────────────────────────────
    if preview:
        print("▶ Stage 4/4  Saving preview (no email sent)...")
        save_email_preview(html_content, "digest_preview.html")
        print("  ✓ Open digest_preview.html in your browser to review\n")
        _print_summary(digest)
        return True

    # ── Stage 4: Send Email ───────────────────────────────────────────────────
    print("▶ Stage 4/4  Sending email via Resend...")
    success = send_digest_email(html_content, plain_content)

    if success:
        print("  ✓ Email delivered to your inbox!\n")
        _print_summary(digest)
        return True
    else:
        print("  ✗ Email delivery failed. Check RESEND_API_KEY.\n")
        return False


def _print_summary(digest: DigestOutput) -> None:
    """Print a clean summary to console after pipeline completes."""
    print("─" * 56)
    print(f"  Summary")
    print("─" * 56)
    for cat in digest.categories:
        print(f"  {cat.emoji}  {cat.category:<12}  {cat.articles_used} articles  →  {len(cat.bullets)} bullets")
    print("─" * 56)
    print(f"  Total   {digest.total_articles} articles  ·  {digest.generation_time_sec}s")
    print("─" * 56 + "\n")


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Daily Intelligence Digest — LangChain Pipeline"
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Save HTML email to digest_preview.html instead of sending"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print plain text digest to console, no email"
    )
    args = parser.parse_args()

    success = run_pipeline(preview=args.preview, dry_run=args.dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
