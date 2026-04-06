# Daily Intelligence Digest
> A personal AI news briefing tool — built with LangChain + Gemini

While you sleep, it reads the world. When you wake up, you're already informed.

---

## What It Does

Fetches news from NewsAPI, GNews, and RSS feeds → summarizes with Gemini via LangChain → sends a dark-themed HTML email to your inbox every morning at 7 AM IST.

**Covers:** World News · Tech & AI · Health & Science · Business · India

---

## Pipeline Architecture

```
Stage 1: News Fetcher
  ├── NewsAPI       (category headlines)
  ├── GNews         (backup articles)
  └── RSS Feeds     (BBC, TechCrunch, The Hindu, WHO...)
          │
          ▼
Stage 2: LangChain LCEL Pipeline
  ├── ChatPromptTemplate
  │     ├── System prompt (rules + output format)
  │     └── User prompt  (articles injected here)
  ├── ChatGoogleGenerativeAI  (Gemini 1.5 Flash)
  └── StrOutputParser         → CategorySummary object
          │
          ▼
Stage 3: World Summary Chain
  └── Second LCEL chain: all categories → one opening paragraph
          │
          ▼
Stage 4: Email Builder
  └── Dark-themed HTML template with category cards
          │
          ▼
Stage 5: Resend API
  └── Email delivered to your inbox ✓
```

---

## Quick Start

### 1. Clone & setup

```bash
git clone https://github.com/yourusername/daily-digest
cd daily-digest
pip install -r requirements.txt
cp .env.example .env
```

### 2. Get your free API keys

| Service | URL | Free tier |
|---|---|---|
| Google AI Studio (Gemini) | https://aistudio.google.com/app/apikey | Unlimited on flash |
| NewsAPI | https://newsapi.org/register | 100 req/day |
| GNews | https://gnews.io | 100 req/day |
| Resend | https://resend.com | 3000 emails/month |

### 3. Fill in `.env`

```env
GOOGLE_API_KEY=your_key_here
NEWS_API_KEY=your_key_here
RESEND_API_KEY=your_key_here
DIGEST_TO_EMAIL=you@gmail.com
DIGEST_FROM_EMAIL=digest@yourdomain.com
```

### 4. Test it

```bash
# Preview in browser (no email sent)
python main.py --preview
open digest_preview.html

# Dry run — prints to console
python main.py --dry-run

# Full run — sends email
python main.py
```

---

## Automate with GitHub Actions

1. Push this repo to GitHub
2. Go to **Settings → Secrets → Actions** and add:
   - `GOOGLE_API_KEY`
   - `NEWS_API_KEY`
   - `GNEWS_API_KEY`
   - `RESEND_API_KEY`
   - `DIGEST_TO_EMAIL`
   - `DIGEST_FROM_EMAIL`
3. GitHub will run at **7:00 AM IST daily** automatically

---

## Project Structure

```
daily-digest/
├── main.py                      ← Entry point / orchestrator
├── requirements.txt
├── .env.example
├── src/
│   ├── config.py                ← Environment variable loader
│   ├── models.py                ← Pydantic data models
│   ├── news_fetcher.py          ← Stage 1: NewsAPI + GNews + RSS
│   ├── summarizer.py            ← Stage 2-3: LangChain LCEL pipeline ⭐
│   ├── email_template.py        ← Stage 4: HTML email builder
│   └── email_sender.py          ← Stage 5: Resend API delivery
└── .github/
    └── workflows/
        └── daily_digest.yml     ← GitHub Actions cron job
```

---

## Customisation

**Add RSS feeds** — edit `rss_feeds` dict in `src/config.py`

**Change categories** — edit `NEWS_CATEGORIES` in `.env`

**Change delivery time** — edit cron in `.github/workflows/daily_digest.yml`
- `30 1 * * *` = 01:30 UTC = 07:00 AM IST

**Change LLM model** — set `GEMINI_MODEL=gemini-1.5-pro` for better quality (slower)

---

## Tech Stack

- **LangChain** — LCEL pipeline with `|` pipe operator
- **Gemini 1.5 Flash** — Fast, free-tier LLM for summarization
- **NewsAPI + GNews + feedparser** — Multi-source news fetching
- **Resend** — Email delivery API
- **GitHub Actions** — Free cloud scheduler (cron)
- **Pydantic** — Data validation at each pipeline stage
