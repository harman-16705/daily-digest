"""
sample_report.py — Generates a sample digest with mock data for demonstration.
"""
from src.models import DigestOutput, CategorySummary
from src.email_template import build_html_email, build_plain_text_email


# ── Sample data ───────────────────────────────────────────────────────────────

sample_digest = DigestOutput(
    date="Saturday, 05 April 2026",
    world_summary="Global markets rallied as central banks signaled coordinated rate cuts, while breakthrough AI regulations were agreed upon by G7 nations. In health news, a promising new treatment for Alzheimer's showed 70% efficacy in late-stage trials.",
    categories=[
        CategorySummary(
            category="Technology",
            emoji="💻",
            headline="AI Regulation Breakthrough: G7 Nations Agree on Unified Framework",
            bullets=[
                "G7 leaders finalized the first international AI safety framework with binding commitments",
                "Open-source AI models will face lighter regulations than proprietary systems",
                "Major tech companies commit to third-party audits before model releases",
                "New framework includes provisions for AI liability and transparency",
            ],
            why_it_matters="These rules will shape how AI develops globally — affecting everything from job markets to privacy rights.",
            articles_used=5,
        ),
        CategorySummary(
            category="Health",
            emoji="🏥",
            headline="Alzheimer's Breakthrough: New Drug Shows 70% Efficacy in Trials",
            bullets=[
                "Phase 3 trials of ALZ-101 showed unprecedented results in slowing cognitive decline",
                "FDA fast-tracks approval process, decision expected by Q3 2026",
                "Drug works by clearing toxic protein buildup in brain tissue",
                "Treatment could be available to patients within 18 months",
            ],
            why_it_matters="Over 55 million people worldwide live with dementia — this could be the most significant treatment advance in decades.",
            articles_used=4,
        ),
        CategorySummary(
            category="Business",
            emoji="📈",
            headline="Markets Surge as Central Banks Hint at Coordinated Rate Cuts",
            bullets=[
                "Federal Reserve, ECB, and Bank of England signal synchronized 0.5% rate reduction",
                "S&P 500 jumped 3.2% on the news, reaching new all-time highs",
                "Dollar weakened against major currencies as yield expectations shifted",
                "Emerging markets saw largest inflows in 18 months",
            ],
            why_it_matters="Lower rates mean cheaper borrowing — affecting mortgages, business loans, and investment strategies.",
            articles_used=6,
        ),
        CategorySummary(
            category="Science",
            emoji="🔬",
            headline="James Webb Telescope Discovers Earth-Like Planet with Water Vapor",
            bullets=[
                "JWST detected water vapor and clouds in atmosphere of K2-18b, 120 light-years away",
                "Planet sits in 'habitable zone' where liquid water could exist on surface",
                "Dimethyl sulfide detected — on Earth, only produced by marine life",
                "Next observations scheduled for late 2026 to confirm biosignatures",
            ],
            why_it_matters="This is humanity's best candidate yet for finding life beyond Earth — and we might have proof within two years.",
            articles_used=3,
        ),
        CategorySummary(
            category="World",
            emoji="🌍",
            headline="Historic Climate Deal: 150 Nations Commit to Ocean Protection",
            bullets=[
                "UN treaty protects 30% of world's oceans by 2030, largest conservation effort ever",
                "Deep-sea mining banned in protected zones, enforcement begins 2027",
                "Major fishing nations agree to 40% catch reductions for endangered species",
                "India pledges $2 billion for coral reef restoration in Indian Ocean",
            ],
            why_it_matters="Oceans absorb 90% of excess heat from climate change — protecting them is critical for planetary health.",
            articles_used=5,
        ),
        CategorySummary(
            category="India",
            emoji="🇮🇳",
            headline="India's Digital Rupee Pilot Expands to 100 Million Users",
            bullets=[
                "RBI announces e-rupee now used by 1 in 7 Indians, up from 12 million last year",
                "Cross-border transactions with UAE and Singapore go live next month",
                "Merchant adoption surges as transaction fees drop to near-zero",
                "Central bank signals potential interest payments on digital rupee holdings",
            ],
            why_it_matters="India's digital currency could become the world's largest — reshaping how 1.4 billion people handle money.",
            articles_used=4,
        ),
    ],
    total_articles=27,
    generation_time_sec=12.4,
)


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Generate HTML email
    html_content = build_html_email(sample_digest)
    plain_content = build_plain_text_email(sample_digest)

    # Save HTML file
    with open("sample_digest.html", "w", encoding="utf-8") as f:
        f.write(html_content)

    # Print plain text to console
    print("\n" + "=" * 60)
    print("  SAMPLE DAILY INTELLIGENCE DIGEST — Plain Text Preview")
    print("=" * 60 + "\n")
    print(plain_content)
    print("\n" + "=" * 60)
    print(f"  ✓ HTML email saved to: sample_digest.html")
    print(f"  ✓ Open it in your browser to see the full email")
    print("=" * 60 + "\n")
