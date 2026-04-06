# Daily Intelligence Digest - CLAUDE.md

## Project Overview

A personal AI news briefing tool that fetches news from multiple sources, summarizes them using Gemini via LangChain, and sends a formatted HTML email digest daily.

## Architecture

```
main.py (entry point)
    └── src/
        ├── config.py         # Environment config & RSS feeds
        ├── models.py         # Pydantic data models
        ├── summarizer.py     # LangChain LCEL pipeline (Gemini)
        └── email_sender.py   # Resend API email delivery
```

## Key Files

- `main.py` - Entry point, orchestrates the full pipeline
- `src/config.py` - Environment variables, RSS feed URLs, categories
- `src/models.py` - Pydantic models for Article, CategorySummary, etc.
- `src/summarizer.py` - LangChain pipeline using Gemini 1.5 Flash
- `src/email_sender.py` - Resend API integration for email delivery

## Running

```bash
# Preview mode (no email sent)
python main.py --preview

# Dry run (prints to console)
python main.py --dry-run

# Full run (sends email)
python main.py
```

## Required Environment Variables

- `GOOGLE_API_KEY` - Gemini API key
- `NEWS_API_KEY` - NewsAPI key
- `GNEWS_API_KEY` - GNews API key
- `RESEND_API_KEY` - Resend email API key
- `DIGEST_TO_EMAIL` - Recipient email
- `DIGEST_FROM_EMAIL` - Sender email

## GitHub Actions

Automated daily runs at 7:00 AM IST via `.github/workflows/daily_digest.yml`

## Notes

- Uses Gemini 1.5 Flash (free tier, fast)
- HTML emails use dark theme styling
- Categories: World, Tech/AI, Health/Science, Business, India