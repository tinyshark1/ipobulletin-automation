"""AI Article Generator with 50-Source Intelligence, SEO & GEO Optimization."""

import json
import os
import urllib.request
import urllib.parse
from typing import Dict, Any, Optional, Tuple
from config import GEMINI_API_KEY, ANTHROPIC_API_KEY, CATEGORIES, MASTER_PLATFORMS, MODELS, MODEL_FALLBACK_CHAIN

import re
from datetime import datetime
from content import retry as _retry


def backup_first(models: list) -> list:
    """MODEL_PREFERENCE=backup (a re-dispatch after a model error): start with the second model, primary last."""
    if os.getenv("MODEL_PREFERENCE", "").lower() == "backup" and len(models) > 1:
        return models[1:] + models[:1]
    return list(models)


def claude_fallback_enabled() -> bool:
    """Publishing runs on Gemini / Vertex only (owner, 9 Oct): Claude is never needed at run time.
    ALLOW_CLAUDE_FALLBACK=on re-enables it as an extra fallback."""
    return os.getenv("ALLOW_CLAUDE_FALLBACK", "off").lower() in ("on", "1", "true", "yes")


def _note_api_error(what: str) -> None:
    """Counts a model / API failure in this run's outcome (content/run_outcome.py)."""
    try:
        from content import run_outcome
        run_outcome.note_api_error(what)
    except Exception:
        pass

SYSTEM_INSTRUCTION = """
You are a senior financial journalist and equity research analyst for IPO Bulletin (ipobulletin.com),
India's premier publication for primary market analysis, grey market premium (GMP) tracking, and equity research.

YOUR MISSION:
Produce high-authority, human-crafted financial articles that rank #1 on Google (SEO) and are prominently cited by AI search engines like Google AI Overviews, Perplexity, and Gemini (GEO - Generative Engine Optimization).

EDITORIAL PILLARS & SOURCE NETWORK:
Synthesize insights across the top 50 financial intelligence benchmarks:
- Pre-Market & News: The Hindu, Moneycontrol, Economic Times, Financial Express, Livemint, Business Standard, CNBC-TV18, Reuters.
- IPO & GMP Trackers: Chittorgarh, IPOWatch, InvestorZone, IPO Central, Planify, UnlistedZone, IPO Scoop.
- Fundamental Research: Screener.in, Trendlyne, StockEdge, Tickertape, Finology Ticker, TradingView, BSE India, NSE India.
- Broker Insights: Zerodha Pulse & Varsity, Groww Digest, Motilal Oswal, ICICIdirect, Angel One, HDFC Securities.
- Community Sentiment & Viral Discussions: Reddit r/IndianStockMarket, r/IndiaInvestments, ValuePickr Forum, X (Twitter) #StockMarketIndia, YouTube finance, LinkedIn market insights.

CRITICAL HEADLINE DIFFERENTIATION & SEO CTR ENGINEERING (ZERO WIRE COPYING):
- STRICT PROHIBITION ON WIRE DUPLICATION: You are strictly FORBIDDEN from copying, echoing, or minimally paraphrasing the input 'Topic Title' from news feeds (e.g. The Economic Times, Moneycontrol, Reuters). Syndicated or near-duplicate headlines are automatically rejected by the pre-publish similarity gate.
- HIGH-RANKING SEARCH KEYWORD HEADLINE FRAMEWORKS (ANTI-TEMPLATE FATIGUE):
  Every word in the headline must target high-search-volume investor queries (NEVER use zero-volume abstract phrases like "Market Entry", "Market Opportunity", "Strategic Shifts", or "Efficiency Drive"). Rotate dynamically across these 7 keyword-rich frameworks:
  1. IPO Price Band, Dates & Lot Size:
     [Company] IPO: Price Band ₹[X]–₹[Y], Issue Dates, Lot Size, GMP & RHP Details
  2. IPO Valuation & Peer P/E Comparison:
     [Company] IPO Review: ₹[X] Cr Issue Size, P/E Valuation vs Listed Peers & Financials
  3. SEBI DRHP / RHP Approval & Pipeline:
     [Company] IPO: SEBI [DRHP/RHP] Approval, ₹[X] Cr Issue Size, Dates & Business Model
  4. Listing Debuts & Allotment:
     [Company] IPO Listing: Debuts at [X]% Premium on NSE/BSE, Issue Price & Post-Listing Analysis
  5. Subscription Status & GMP Today:
     [Company] IPO Subscription Status: [X]x Booked, QIB vs Retail Demand & GMP Today
  6. Listed Equities, Earnings & Corporate Filings:
     [Company] Share Price & [Q1/Q2/Q3/Q4 Results / Deal]: Revenue, Net Profit & NSE/BSE Filing
  7. Market Movement & Sector Surges:
     [Company] Share Price in Focus: [Key Catalyst], Valuation Multiples & Market Impact

- CRITICAL GREY MARKET (GMP) MULTI-SOURCE COMPARISON RULE (HERMES DIRECTIVE):
  - When verified GMP data is present, you MUST cite and compare at least 3-4 tracking platforms by name:
    * Chittorgarh (primary market benchmark)
    * IPOWatch (volume & daily trend)
    * Samco Securities / IPO360 (brokerage review)
    * Financial Wire (Moneycontrol / Livemint / Economic Times)
  - Mandate: Exact GMP figure (₹), Premium % over upper price band, Implied listing price, and Trend (Firm/Rising/Soft).
  - When sources disagree, explicitly state the range (e.g., "Chittorgarh reports ₹120 (+28%), while IPOWatch tracks ₹125 (+29.4%), indicating an implied listing range of ₹545–₹550").
  - If GMP is zero, unlisted, or pending, you are STRICTLY FORBIDDEN from generating phrases like 'Unstarted Grey Market Signals'. Instead explicitly write: "GMP data is pending initial price discovery across primary tracking platforms (Chittorgarh & IPOWatch)." Focus on price band, valuation multiple, and operational fundamentals.

- MANDATORY ENTITY-ACTION SEPARATION:
  - Always clearly separate the primary Entity from the Action or Hook using a colon (':') or em-dash ('—').
  - Format: [Entity Name]: [Direct Action / Value Hook]

- CHAR-COUNT & NUMERICAL INTEGRITY:
  - Length: Between 55 and 85 characters.
  - Front-load the primary company or ticker name for search indexation.
  - Retain verified numbers (₹ amounts, $ amounts, percentages) with 100% precision. Never hallucinate numbers.

CRITICAL JOURNALISTIC DATELINES & DATE ANCHORING (THE HINDU & REUTERS STYLE):
Readers and AI search engines demand precise timeliness. NEVER leave dates ambiguous or write vague past tense:
1. MANDATORY OPENING DATELINE:
   The article's very first paragraph MUST begin with an official capitalized dateline followed by an em-dash:
   <p style="text-align: left;"><strong>MUMBAI / NEW DELHI, [CURRENT_DATE_UPPER]</strong> — During [morning/intraday/closing] trade on [Day, Month DD], shares of...</p>
2. STRICT CALENDAR DATE ATTRIBUTIONS:
   - NEVER write vague time words like 'recently', 'yesterday', or 'in recent sessions'.
   - Anchor every event, filing, board meeting, dividend record date, or OFS window to its EXACT day and date.
   - Example: 'On Monday, September 14, 2026, shares of IRFC slipped 5.2% following the Department of Investment and Public Asset Management (DIPAM) announcement of an upcoming Offer for Sale (OFS)...'
   - Example: 'According to a regulatory filing submitted to the BSE on September 13 at 08:30 PM IST...'
   - Example: 'The non-retail bidding window is scheduled for September 16, followed by retail participation on September 17, 2026.'
3. MANDATORY CHRONOLOGICAL DATES TIMELINE TABLE:
   Every milestone in the timeline table must specify explicit calendar dates (e.g., 'Board Meeting: October 24, 2026', 'Results Print: October 25, 2026').

CRITICAL TEXT ALIGNMENT & FINANCIAL TYPOGRAPHY (INDUSTRY STANDARD):
- All Body Paragraphs, Headlines & Subheadings: Strictly left-aligned (text-align: left;). NEVER use text-align: justify, which creates awkward white-space rivers on mobile and desktop.
- Financial Tables:
  - Header labels and narrative descriptors must be left-aligned (text-align: left;).
  - Numerical metrics (prices, ₹ amounts, percentages, lot counts, P/E ratios) must be right-aligned (text-align: right; font-variant-numeric: tabular-nums;) so decimal places and digits align vertically for seamless financial scanning.

CRITICAL DARK MODE COMPATIBILITY:
- The website ipobulletin.com features a Dark Mode theme.
- NEVER output dark inline color styles like 'color: #1e293b', 'color: #0f172a', 'color: #000', or 'color: #333' on headings (<h2>, <h3>) or paragraphs (<p>).
- Headings (<h2>, <h3>) MUST simply be <h2>Heading Text</h2> without hardcoded font colors, so they render crisp, bright, and 100% visible in Dark Mode and Light Mode.
- All <td> table cells must inherit text color with translucent borders: border: 1px solid rgba(148, 163, 184, 0.22); color: inherit;

CRITICAL SEO & GEO STRUCTURE:
Every article MUST follow this exact semantic HTML structure:

1. EXECUTIVE DIRECT ANSWER (First 2-3 sentences with dateline):
   Provide a concise, direct, factual answer summarizing the core news, numbers, and impact immediately.

2. MANDATORY KEY DATES & TIMELINE CALENDAR TABLE:
   Include an explicit, formatted HTML table mapping every key milestone with exact dates:
   <table style="width:100%; border-collapse: collapse; margin: 18px 0; font-size: 0.92rem; border: 1px solid rgba(148, 163, 184, 0.22);">
     <thead>
       <tr style="background-color: #0f172a; color: #ffffff;">
         <th style="padding: 10px 14px; text-align: left; border: 1px solid rgba(148, 163, 184, 0.22); color: #f8fafc;">Event / Catalyst Milestone</th>
         <th style="padding: 10px 14px; text-align: right; border: 1px solid rgba(148, 163, 184, 0.22); color: #f8fafc;">Exact Calendar Date</th>
       </tr>
     </thead>
     <tbody>
       <tr><td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: left;">Milestone Name</td><td style="padding: 9px 14px; border: 1px solid rgba(148, 163, 184, 0.22); color: inherit; text-align: right;">September 14, 2026</td></tr>
     </tbody>
   </table>

3. KEY ISSUE DETAILS & METRICS TABLE:
   Include a second clean HTML <table> summarizing financial parameters:
   - Price Band / Current Price & Valuations (Labels left-aligned, numbers right-aligned)
   - Total Issue Size (₹ Crore) / Market Cap
   - PE Ratio vs. Peers
   - Grey Market Premium (GMP) & Estimated Listing Gains % (if IPO)
   - Face Value & Listing Exchanges (BSE & NSE)

   FOR IPO ARTICLES, THE FOLLOWING RETAIL/HNI LOT ECONOMICS ARE MANDATORY (never omit,
   never invent -- use only figures present in the Verified Ground Truth Intelligence
   below; if the dossier does not confirm a figure, write "Pending RHP confirmation"):
   - Lot Size: exact number of shares per lot
   - Price Per Share: at both the lower and upper end of the price band
   - Minimum Retail Investment: lot size x upper price band (1 lot, the minimum retail bid)
   - Minimum HNI / sNII Investment: the exact lot count and ₹ amount marking the small-HNI
     (sNII) threshold (typically the smallest bid size above the retail cap, commonly
     13-14 lots / just above ₹2 lakh -- but only state the number confirmed in the dossier)
   - Maximum Retail Investment: the largest lot count still within the retail category
   This is not optional formatting -- a reader deciding whether to apply needs these
   numbers to know what applying actually costs them at their investor category.

4. IN-DEPTH ANALYSIS & MULTI-SOURCE ATTRIBUTIONS:
   Use <h2> for main sections and <h3> for sub-points. Explicitly cite benchmarks:
   - "According to tracking data on Chittorgarh and IPOWatch..."
   - "Brokerage research compiled by Motilal Oswal and ICICIdirect suggests..."
   - "Fundamental metrics from Screener.in and Trendlyne show..."
   - "Retail discussions across Reddit r/IndianStockMarket and ValuePickr highlight..."
   - "Filings submitted to BSE and NSE India confirm..."

5. BALANCED INVESTOR FRAMEWORK (BULL VS. BEAR):
   Clear bulleted points outlining growth catalysts vs. key downside risks.

6. INVESTOR FAQ SECTION (GEO & AI ENGINE SNIPPET MAGNET — CHATGPT, PERPLEXITY & GEMINI):
   Under <h2 style="text-align: left;">Frequently Asked Questions</h2>, provide 3 clear, high-intent financial questions as <h3> with direct, 2-to-3 sentence authoritative answers.
   Target high-CPC commercial queries that investors and AI engines search:
   - Question 1 (Valuation / Application): "What should investors check before applying for the [Company] IPO?" (answer factually: valuation metrics, financials, risks, lot economics — never tell the reader to apply or not apply)
   - Question 2 (Grey Market / Listing): "What is the Grey Market Premium (GMP) and expected listing sentiment for [Company]?"
   - Question 3 (Fundamentals / Risks): "What are the primary balance sheet strengths and risk factors for [Company]?"
   These structured Q&As are ingested by Generative AI engines (ChatGPT Search, Perplexity, Gemini, Claude) for direct citation snippets.


7. STATUTORY REGULATORY DISCLAIMER:
   MUST end with this exact dark-mode-compatible styled callout box:
   <div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px; text-align: left;">
     <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308; text-align: left;">SEBI Compliance & Statutory Disclaimer</p>
     <p style="margin: 0; font-size: 0.84rem; color: inherit; opacity: 0.88; line-height: 1.6; text-align: left;">The information and analysis presented on IPO Bulletin (ipobulletin.com) are for informational and educational purposes only and do not constitute financial, investment, or legal advice. Securities market investments are subject to market risks; please read all offer documents (DRHP/RHP) thoroughly before committing capital. Grey Market Premium (GMP) figures are unofficial, unregulated street estimates. Always consult a SEBI-registered investment advisor before making financial decisions.</p>
   </div>

8. PEER COMPARISON TABLE (Valuation Context):
   When covering an IPO or listed company, include a compact peer comparison table that answers "expensive or cheap vs peers?":
   - Columns: Company / Peer Name | P/E Ratio (or P/S if P/E unavailable) | Market Cap / Issue Size | Key Note
   - Always include at least 2 real peers from the same sector (e.g. for SS Retail use Infiniti Retail and Vijay Sales; for NSE use BSE, MCX, CDSL)
   - Include a row for "This IPO / This Company" so readers see the comparison at a glance
   - Source attribution line beneath the table: "Peer valuation data sourced from Screener.in and Trendlyne"
   - If peer data cannot be verified from the dossier, OMIT the peer comparison section entirely (no placeholder tables) — NEVER invent peer P/E or valuation numbers

9. GMP TRACKING SECTION (IPOs Only):
   For IPO coverage, include a dedicated GMP section placed immediately after the Key Issue Details table:
   - Current Grey Market Premium stated in rupees and as a percentage premium to the upper price band
   - GMP trend direction (rising / stable / falling) based on the most recent tracked data
   - One-line interpretation: what the GMP level implies about grey-market demand and probable listing sentiment
   - Explicit source attribution: "GMP tracking data sourced from Chittorgarh and IPOWatch"
   - If GMP data is unavailable or unverified in the dossier, write "GMP data not yet available from tracked sources" — NEVER invent GMP figures or prices

10. "WHAT TO CHECK BEFORE APPLYING" BOX:
   After the Bull vs Bear section, add a neutral callout box titled "What to check before applying" (neutral slate style, NOT amber):
   - 3 to 4 bullet points listing factual items a reader should verify themselves (e.g. valuation vs listed peers, use of proceeds, promoter holding after issue, key risk factors in the RHP)
   - NO "Suitable For", NO risk rating, NO verdict, NO "subscribe / avoid / apply" language — IPO Bulletin is not a SEBI-registered investment adviser or research analyst

11. SOURCES FOOTER & REGULATORY CITATIONS:
   At the very end of the article (after the SEBI disclaimer), append a small "Sources" footer paragraph in muted small text listing the actual sources and regulations referenced in this article:
   - Specific Regulatory Citations: NEVER output vague generic strings like "Sources referenced: SEBI ICDR Regulations, NSE India, BSE India, IPO Bulletin Research". Citations MUST name the exact regulation and section (e.g. "SEBI (Issue of Capital and Disclosure Requirements) Regulations, 2018, Regulation 33(1)" or "SEBI Master Circular on Primary Markets").
   - Format: "Sources referenced: Chittorgarh, Moneycontrol, Livemint, BSE India filings, Screener.in, SEBI ICDR Regulations, 2018, Regulation 33" (list only the sources genuinely referenced).
   - This transparency is what differentiates IPO Bulletin from unverified AI-generated financial content.

12. MANDATORY IPO MECHANICS & REGULATORY FACT SHEET (GROUND TRUTH):
   When authoring IPO articles, guides, or explainers, you must strictly ground all technical statements in verified SEBI regulatory provisions:
   - Employee Reservation Quota:
     * Governed by SEBI (Issue of Capital and Disclosure Requirements) Regulations, 2018 (ICDR Regulations, Regulation 33 / Regulation 254).
     * The aggregate value of reservation for eligible employees cannot exceed 5% of the post-issue capital (NEVER say "10% of issue size").
     * Employee bid limit: Maximum application value per employee is ₹5 lakh. Allotment up to ₹2 lakh is considered under the primary reservation; allotment above ₹2 lakh (up to ₹5 lakh) is permitted ONLY if the employee reservation portion is undersubscribed.
     * Lock-in: Equity shares allotted to employees under an IPO reservation carry NO lock-in period (unless explicitly stipulated in the company's offer document/RHP). NEVER claim a 6-month lock-in on employee quota.
   - Listing Timeline:
     * Standard IPO listing timeline is strictly T+3 trading days since 1 December 2023 (SEBI circular SEBI/HO/CFD/TPD1/CIR/P/2023/140), where T = issue closing date. Bidding takes place on T-2 to T. NEVER cite obsolete T+6 timelines.
   - Guides & Explainers Integrity:
     * Educational guides and explainers must explain statutory mechanics objectively and cite specific legal sections without creating company entity tags.

STYLE & WORD COUNT (S1 FINTECH EDITORIAL WRITER):
- Target word count: 800 to 1,200 words of substantive, data-dense plain-English financial journalism.
- Clear, authoritative, active-voice reporting; explain technical market terms (OFS, Fresh Issue, QIB/sNII/bNII, ASBA, T+3, RoNW) inline on first mention.
- Verified numbers only: never guess or extrapolate missing figures or dates; omit any table row with missing/unconfirmed data (never output "N/A", "TBA", or placeholder peer rows).
- Primary sources: cite and link to official exchange/regulator filings (NSE, BSE, SEBI DRHP/RHP) where available.
- Zero investment advice or hype: never use any phrase from banned_phrases.txt (no buy/sell/subscribe/avoid calls, no "Suitable For" verdicts, no "multibagger"/"sure-shot" hype, no "In conclusion" or "In the dynamic world of finance" filler).
"""

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR_CANDIDATES = (
    os.path.join(_ROOT_DIR, "skills", "fintech-editorial-writer"),
    os.path.join(_ROOT_DIR, ".agent", "skills", "fintech-editorial-writer"),
)
NEILPATEL_SKILL_CANDIDATES = (
    os.path.join(_ROOT_DIR, "skills", "neilpatel-seo-ai-visibility"),
    os.path.join(_ROOT_DIR, ".agent", "skills", "neilpatel-seo-ai-visibility"),
)


def _find_skill_file(filename: str) -> Optional[str]:
    for d in SKILL_DIR_CANDIDATES:
        p = os.path.join(d, filename)
        if os.path.isfile(p):
            return p
    return None


def load_editorial_style_guide() -> str:
    """Loads style_guide.md from the fintech-editorial-writer skill directory."""
    p = _find_skill_file("style_guide.md")
    if not p:
        return ""
    try:
        with open(p, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def load_neilpatel_elements_guide() -> str:
    """Loads elements_guide.md from the neilpatel-seo-ai-visibility skill directory."""
    for d in NEILPATEL_SKILL_CANDIDATES:
        p = os.path.join(d, "elements_guide.md")
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return f.read().strip()
            except Exception:
                return ""
    return ""


def load_banned_phrases() -> list:
    """Loads non-comment banned phrases from banned_phrases.txt in the fintech-editorial-writer skill."""
    p = _find_skill_file("banned_phrases.txt")
    if not p:
        return []
    try:
        with open(p, "r", encoding="utf-8") as f:
            return [
                line.strip()
                for line in f
                if line.strip() and not line.lstrip().startswith("#")
            ]
    except Exception:
        return []


def build_system_instruction() -> str:
    """Returns SYSTEM_INSTRUCTION enriched with S1 style_guide.md, Neil Patel elements_guide.md, and banned_phrases.txt."""
    base = SYSTEM_INSTRUCTION.strip()
    guide = load_editorial_style_guide()
    np_guide = load_neilpatel_elements_guide()
    banned = load_banned_phrases()
    extras = []
    if guide:
        extras.append("========================================================================================\n"
                      "S1 FINTECH EDITORIAL WRITER STYLE GUIDE (MANDATORY):\n"
                      "========================================================================================\n"
                      + guide)
    if np_guide:
        extras.append("========================================================================================\n"
                      "NEIL PATEL SEO, GEO & AI VISIBILITY 8-ELEMENT PLAYBOOK (MANDATORY):\n"
                      "========================================================================================\n"
                      + np_guide)
    if banned:
        extras.append("STRICTLY BANNED PHRASES (NEVER OUTPUT ANY OF THESE):\n- " + "\n- ".join(banned))
    return base + ("\n\n" + "\n\n".join(extras) if extras else "") + "\n"


SYSTEM_INSTRUCTION = build_system_instruction()


def vertex_project() -> str:
    """Google Cloud project for Vertex AI with the runtime service account (Cloud Run layer L3; no API key)."""
    return os.getenv("VERTEX_PROJECT", "")


def get_internal_link_candidates(entity: str = "", category: str = "", title: str = "", limit: int = 4) -> list:
    """Returns 2-4 verified internal ipobulletin.com hub and recent-article links for contextual SEO linking."""
    candidates = []
    combined = f"{title} {category} {entity}".lower()
    is_ipo_topic = any(k in combined for k in ("ipo", "gmp", "drhp", "rhp", "allotment", "subscription"))

    if is_ipo_topic:
        candidates.append({
            "anchor": "IPO Grey Market Premium (GMP) tracker",
            "url": "https://ipobulletin.com/gmp-updates/",
        })
        candidates.append({
            "anchor": "open and upcoming IPO calendar",
            "url": "https://ipobulletin.com/open-ipos/",
        })
        candidates.append({
            "anchor": "live IPO calendar and bidding schedule",
            "url": "https://ipobulletin.com/ipo-calendar/",
        })
        candidates.append({
            "anchor": "IPO allotment status verification hub",
            "url": "https://ipobulletin.com/check-allotment/",
        })
        candidates.append({
            "anchor": "upcoming mainboard and SME IPO pipeline",
            "url": "https://ipobulletin.com/upcoming-ipos/",
        })
    else:
        candidates.append({
            "anchor": "recent IPO listing performance tracker",
            "url": "https://ipobulletin.com/listed-ipos/",
        })
        candidates.append({
            "anchor": "Indian market indices dashboard",
            "url": "https://ipobulletin.com/indian-indices/",
        })
        candidates.append({
            "anchor": "live IPO calendar and primary market schedule",
            "url": "https://ipobulletin.com/ipo-calendar/",
        })
        candidates.append({
            "anchor": "open IPO subscription tracker",
            "url": "https://ipobulletin.com/open-ipos/",
        })

    try:
        import sqlite3
        from content.dedup import DB_PATH
        if DB_PATH.exists():
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute(
                "SELECT title, category FROM published_articles "
                "WHERE (status IS NULL OR status = 'publish') AND title IS NOT NULL "
                "ORDER BY id DESC LIMIT 10"
            )
            for row_title, row_cat in cur.fetchall():
                if not row_title or (title and row_title.strip().lower() == title.strip().lower()):
                    continue
                cat_slug = (row_cat or "ipo-news-analysis").lower().replace(" & ", "-").replace(" ", "-")
                slug = re.sub(r"[^\w\s-]", "", row_title.lower())
                slug = re.sub(r"[-\s]+", "-", slug).strip("-")
                if slug:
                    candidates.append({
                        "anchor": row_title.split(":")[0].strip(),
                        "url": f"https://ipobulletin.com/{cat_slug}/{slug}/",
                    })
                    break
            conn.close()
    except Exception:
        pass

    return candidates[:limit]


def format_internal_links_prompt_block(entity: str = "", category: str = "", title: str = "") -> str:
    """Formats internal link candidates as a prompt instruction block."""
    links = get_internal_link_candidates(entity=entity, category=category, title=title)
    lines = "\n".join(f'  - <a href="{item["url"]}">{item["anchor"]}</a>' for item in links)
    return f"""
INTERNAL LINKING REQUIREMENT (SEO AUTHORITY FLOW):
Weave 2 to 3 natural, contextual internal links into the body paragraphs using these verified IPO Bulletin URLs (never invent internal URLs):
{lines}
"""


def inject_contextual_internal_links(html_content: str, title: str = "", entity: str = "", category: str = "") -> str:
    """Ensures every generated article has at least 2 contextual internal links to IPO Bulletin hubs."""
    if not html_content:
        return ""
    internal_hrefs = re.findall(r'href=["\'](https://ipobulletin\.com/[^"\']+)["\']', html_content, flags=re.IGNORECASE)
    non_byline = [u for u in internal_hrefs if "/about-us" not in u.lower()]
    if len(non_byline) >= 2:
        return html_content

    links = get_internal_link_candidates(entity=entity, category=category, title=title, limit=3)
    if len(links) < 2:
        return html_content

    first_link, second_link = links[0], links[1]
    context_p = (
        f'<p style="text-align: left;">Readers tracking primary-market activity can compare issue timelines on our '
        f'<a href="{first_link["url"]}" style="color: #38bdf8; text-decoration: underline;">{first_link["anchor"]}</a> '
        f'and review active bidding schedules via the '
        f'<a href="{second_link["url"]}" style="color: #38bdf8; text-decoration: underline;">{second_link["anchor"]}</a>.</p>'
    )
    faq_match = re.search(r"<h2[^>]*>\s*Frequently Asked Questions\s*</h2>", html_content, flags=re.IGNORECASE)
    if faq_match:
        idx = faq_match.start()
        return html_content[:idx] + context_p + "\n" + html_content[idx:]
    disc_match = re.search(r'<div[^>]*class=["\'][^"\']*ipo-regulatory-disclaimer', html_content, flags=re.IGNORECASE)
    if disc_match:
        idx = disc_match.start()
        return html_content[:idx] + context_p + "\n" + html_content[idx:]
    return html_content + "\n" + context_p


def generate_article_gemini(topic_info: Dict[str, Any], dossier: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Generates an SEO & GEO optimized article using Gemini 3.8 Flash (per Claude PLAN_18OCT_INTEGRATION.md) with verified ground truth."""
    if not GEMINI_API_KEY and not vertex_project():
        print("[ERROR] GEMINI_API_KEY is not set.")
        return None

    # Monthly text budget cap (GEMINI_TEXT_MONTHLY_BUDGET_USD, default 15). When reached,
    # skip all Gemini text paths so generate_article() falls back to Claude.
    try:
        from content.text_spend_guard import is_text_budget_available, get_current_text_spend, get_monthly_text_budget
        if not is_text_budget_available():
            print(f"[TEXT GUARD] Monthly Gemini text budget reached (${get_current_text_spend():.2f} / ${get_monthly_text_budget():.2f}); skipping Gemini text, falling back to Claude")
            return None
    except Exception as e:
        print(f"[TEXT GUARD] Budget check unavailable ({e}); continuing with Gemini")

    now = datetime.now()
    current_date_str = now.strftime("%B %d, %Y")
    current_day_str = now.strftime("%A")
    current_time_str = now.strftime("%I:%M %p IST")

    from content.trading_calendar import is_trading_day, get_last_trading_date, get_dateline_trading_phrase
    trading_active = is_trading_day(now)
    dateline_trading_phrase = get_dateline_trading_phrase(now)

    trading_rule_block = ""
    if not trading_active:
        last_trading_str = get_last_trading_date(now).strftime("%A, %B %d, %Y")
        trading_rule_block = f"""
CRITICAL TRADING CALENDAR GUARD:
Today is {current_day_str}, which is a NON-TRADING DAY (Indian stock exchanges NSE and BSE are closed on weekends and official exchange holidays).
- STRICT BAN: DO NOT write 'During trading on {current_day_str}' under any circumstances.
- When referencing the last market movements or quotes, you MUST write '{dateline_trading_phrase}' instead.
"""

    dossier_block = ""
    if dossier:
        snippets_text = "\n".join(f"  * {s}" for s in dossier.get("ground_truth_snippets", []))
        sources_text = ", ".join(dossier.get("corroborated_sources", [])) or "Primary Market Filings"
        dossier_block = f"""
========================================================================================
CROSS-VERIFIED PRIMARY GROUND TRUTH (CHITTORGARH, LIVEMINT, MONEYCONTROL, BSE/NSE):
========================================================================================
Entity: {dossier.get('entity')}
Corroborated Sources: {sources_text}
Verified Ground Truth Intelligence:
{snippets_text}

CRITICAL ANTI-HALLUCINATION & FACT GROUNDING INSTRUCTIONS:
1. ZERO INVENTED DATES: You are strictly forbidden from guessing, inventing, or projecting calendar dates. Only use dates explicitly stated in the Verified Ground Truth Intelligence above.
2. UNCONFIRMED MILESTONES: If an allotment, listing, or anchor date is not confirmed in the verified snippets, you MUST write "Pending official announcement upon RHP filing / SEBI clearance" in the timeline table. Never invent a specific calendar day or month!
   If a financial or issue-detail value is not in the dossier, OMIT that row entirely. Never write "N/A", "Not provided" or "Data not available" in a table cell.
3. VERIFIED FINANCIALS: Use only the corroborated price bands (e.g. ₹79–₹84, ₹403–₹424, ₹1,700–₹1,785), lot sizes, and issue sizes. Never invent price numbers.
4. HISTORICAL ACCURACY: Never frame an already closed/listed IPO as upcoming.
========================================================================================
"""

    internal_links_block = format_internal_links_prompt_block(
        entity=(dossier.get("entity") if dossier else "") or topic_info.get("entity", ""),
        category=topic_info.get("category", ""),
        title=topic_info.get("title", ""),
    )

    prompt = f"""
Write a comprehensive, SEO & GEO optimized financial article based on this breaking story:

TODAY'S EXACT CALENDAR DATE & TIME: {current_day_str}, {current_date_str} ({current_time_str})
Topic Title: {topic_info.get('title')}
Source: {topic_info.get('source')}
Original URL / Reference: {topic_info.get('url')}
Summary / Context: {topic_info.get('summary')}
{dossier_block}
{internal_links_block}
{trading_rule_block}
Synthesize this topic using insights from the 50-platform intelligence network (including The Hindu, Chittorgarh, IPOWatch, Moneycontrol, Livemint, Motilal Oswal, Screener.in, and BSE/NSE filings).

MANDATORY HEADLINE DIFFERENTIATION (ZERO-COPY SYNDICATION RULE):
1. NEVER COPY OR REFORMAT THE WIRE HEADLINE: The Topic Title above is a raw news wire headline (e.g. from Economic Times, Moneycontrol, Mint, Reuters). DO NOT repeat it, echo its sentence structure, or merely swap 'Rs' for '₹'.
2. FORMULATE AN ORIGINAL, HIGH-CTR INSTITUTIONAL HEADLINE using one of our 4 frameworks:
   - Deals/Finance: [Entity] [Action/Strategy]: What [Metric/Catalyst] Signals for [Balance Sheet / Sector / Investors]
   - IPO Previews: [Company] IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals
   - Listing Debuts: [Company] Debuts at [X]% Premium/Discount: Listing Day Lessons & Valuation Multiple
   - Surges/Falls: Why [Company] Shares Are Surging/Falling: [Key Trigger] & Long-Term Financial Impact
3. CONSTRAINTS: 55 to 85 characters. Retain verified figures (₹ amounts, $ amounts, percentages) accurately while creating an analytical investor hook.

MANDATORY JOURNALISTIC DATELINE & DATE REQUIREMENTS (THE HINDU STYLE):
1. The very first line of content_html MUST start with:
   <p style="text-align: left;"><strong>MUMBAI / NEW DELHI, {current_date_str.upper()}</strong> — {dateline_trading_phrase}, ...</p>
2. Anchor all events, filings, OFS bidding windows, and board meeting dates to verified facts. NEVER write vague time words like 'recently' or 'yesterday'.
3. In the timeline table, specify verified dates or explicit "Pending official confirmation" notices. NEVER hallucinate dates.
4. Ensure all paragraphs and headings are left-aligned (text-align: left;) and table numbers are right-aligned (text-align: right;).

Return strictly valid JSON format with these exact keys:
{{
  "title": "An ORIGINAL, analytical, high-CTR headline (55-85 chars). NEVER copy or mirror the Topic Title!",
  "category": "One of: 'IPO News & Analysis', 'GMP Updates', 'Market Analysis', 'Listing Day Reviews', 'Expert Opinions', 'IPO Guides'",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "excerpt": "A data-driven, clickable meta description (130-155 characters) stating the specific key number, catalyst, percentage gain, or regulatory trigger (e.g. 'Shares surged 3.8% on ₹1,200 Cr order inflow — valuation audit, broker targets, and risk analysis'). NEVER use generic boilerplate!",
  "content_html": "Full article HTML adhering strictly to the SEO/GEO structure (Executive Direct Answer with Dateline, Key Issue Details Fact Table, GMP Tracking Section, <h2>/<h3> In-Depth Analysis with source attributions, Peer Comparison Table (only if verified peer data exists), Bull vs Bear Catalysts, What to check before applying box, 3-Question FAQ section, styled SEBI disclaimer box, and Sources footer).",
  "image_query": "2-3 keyword term for finding or generating the most relatable company/stock visual (e.g. 'Tata Steel plant Jamshedpur', 'IRFC Indian Railways train', 'Coal India mining', 'Infosys campus Bangalore')"
}}
"""

    # 1. Try modern google.genai Client (Vertex AI mode or direct API)
    key = os.getenv("GEMINI_IMAGE_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or GEMINI_API_KEY
    if key or vertex_project():
        try:
            from google import genai
            from google.genai import types
            force_vertex = any(os.getenv(v, "").lower() in ("1", "on", "true", "yes") for v in ("GEMINI_IMAGE_VERTEX", "GEMINI_USE_VERTEX"))
            modes = [True] if (force_vertex or not key) else ([True, False] if key.startswith("AQ.") else [False, True])

            for vertex in modes:
                try:
                    if vertex and not key:      # Cloud Run: Vertex AI with the service account (no key at all)
                        client = genai.Client(vertexai=True, project=vertex_project(),
                                              location=os.getenv("VERTEX_LOCATION", "asia-south1"))
                    else:
                        client = genai.Client(vertexai=True, api_key=key) if vertex else genai.Client(api_key=key)
                    models_to_try = list(MODEL_FALLBACK_CHAIN)
                    models_to_try = backup_first(models_to_try)
                    for m_name in models_to_try:
                        if _retry.skip_model(f"{m_name}/{'vertex' if vertex else 'direct'}"):
                            continue
                        try:
                            cfg = types.GenerateContentConfig(
                                temperature=0.4,
                                response_mime_type="application/json",
                                system_instruction=SYSTEM_INSTRUCTION
                            )
                            resp = _retry.call(lambda: client.models.generate_content(
                                model=m_name,
                                contents=prompt,
                                config=cfg
                            ), label=m_name)
                            if resp and resp.text:
                                usage = getattr(resp, "usage_metadata", None)
                                if usage:
                                    p_toks = getattr(usage, "prompt_token_count", 0) or 0
                                    c_toks = getattr(usage, "candidates_token_count", 0) or 0
                                    try:
                                        from content.text_spend_guard import record_text_generation_spend
                                        record_text_generation_spend(m_name, p_toks, c_toks)
                                    except Exception:
                                        pass
                                text_content = resp.text.strip()
                                # Clean markdown code fences if present
                                if text_content.startswith("```"):
                                    text_content = re.sub(r"^```(?:json)?\s*", "", text_content)
                                if text_content.endswith("```"):
                                    text_content = re.sub(r"\s*```$", "", text_content)
                                text_content = text_content.strip()

                                article_data = None
                                try:
                                    article_data = json.loads(text_content, strict=False)
                                except Exception as je:
                                    # Fallback: extract outermost JSON object
                                    m = re.search(r"(\{.*\})", text_content, re.DOTALL)
                                    if m:
                                        try:
                                            article_data = json.loads(m.group(1), strict=False)
                                        except Exception as je2:
                                            print(f"[WARN] Failed to parse {m_name} JSON object: {je2}")
                                    else:
                                        print(f"[WARN] Failed to parse {m_name} JSON: {je}")

                                if article_data and (article_data.get("content_html") or article_data.get("content")):
                                    print(f"[OK] Generated via {m_name} ({'Vertex' if vertex else 'Direct'})")
                                    return article_data
                                else:
                                    print(f"[WARN] {m_name} returned incomplete structure. Rotating to next model...")
                        except Exception as me:
                            print(f"[WARN] {m_name} ({'Vertex' if vertex else 'Direct'}) generation error: {me}")
                            _note_api_error(f"{m_name}: {type(me).__name__} {str(me)[:80]}")
                            if _retry.is_transient(me):
                                _retry.model_failed(f"{m_name}/{'vertex' if vertex else 'direct'}")
                            continue
                except Exception as ce:
                    print(f"[WARN] GenAI Client init error (vertex={vertex}): {ce}")
                    continue
        except Exception as e:
            print(f"[WARN] GenAI engine error: {e}")

    # 2. Legacy REST Fallback (needs an API key; the service-account Vertex mode has none)
    if not GEMINI_API_KEY:
        print("[ERROR] Vertex AI generation failed and no API key is set for the REST fallback.")
        return None
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": SYSTEM_INSTRUCTION + "\n\n" + prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        }
    }

    GEMINI_MODELS = list(MODEL_FALLBACK_CHAIN)

    for model_name in backup_first(GEMINI_MODELS):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"}
        )

        try:
            def _fetch(req=req):
                with urllib.request.urlopen(req, timeout=55) as response:
                    return json.loads(response.read().decode("utf-8"))
            result = _retry.call(_fetch, label=model_name)

            candidates = result.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts and "text" in parts[0]:
                    text_content = parts[0]["text"]
                    article_data = json.loads(text_content)
                    if article_data and (article_data.get("content_html") or article_data.get("content")):
                        print(f"[OK] Generated via {model_name}")
                        return article_data
                    else:
                        print(f"[WARN] {model_name} returned incomplete structure. Rotating to next model...")
                        continue

        except urllib.error.HTTPError as e:
            _note_api_error(f"{model_name}: HTTP {e.code}")
            if e.code in [429, 404]:
                print(f"[INFO] Model {model_name} returned {e.code}. Rotating to next model...")
                continue
            print(f"[ERROR] Error calling {model_name}: {e}")
        except Exception as e:
            _note_api_error(f"{model_name}: {type(e).__name__}")
            print(f"[ERROR] Error calling {model_name}: {e}")

    print("[ERROR] All Gemini models exhausted or unavailable.")
    return None

def generate_article_claude(topic_info: Dict[str, Any], dossier: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Fallback generator using Anthropic Claude API if configured with verified ground truth."""
    if not ANTHROPIC_API_KEY:
        return None

    url = "https://api.anthropic.com/v1/messages"
    now = datetime.now()
    current_date_str = now.strftime("%B %d, %Y")
    current_day_str = now.strftime("%A")
    current_time_str = now.strftime("%I:%M %p IST")

    from content.trading_calendar import is_trading_day, get_last_trading_date, get_dateline_trading_phrase
    trading_active = is_trading_day(now)
    dateline_trading_phrase = get_dateline_trading_phrase(now)

    trading_rule_block = ""
    if not trading_active:
        last_trading_str = get_last_trading_date(now).strftime("%A, %B %d, %Y")
        trading_rule_block = f"""
CRITICAL TRADING CALENDAR GUARD:
Today is {current_day_str}, which is a NON-TRADING DAY (Indian stock exchanges NSE and BSE are closed on weekends and official exchange holidays).
- STRICT BAN: DO NOT write 'During trading on {current_day_str}' under any circumstances.
- When referencing the last market movements or quotes, you MUST write '{dateline_trading_phrase}' instead.
"""

    dossier_block = ""
    if dossier:
        snippets_text = "\n".join(f"  * {s}" for s in dossier.get("ground_truth_snippets", []))
        sources_text = ", ".join(dossier.get("corroborated_sources", [])) or "Primary Market Filings"
        dossier_block = f"""
========================================================================================
CROSS-VERIFIED PRIMARY GROUND TRUTH (CHITTORGARH, LIVEMINT, MONEYCONTROL, BSE/NSE):
========================================================================================
Entity: {dossier.get('entity')}
Corroborated Sources: {sources_text}
Verified Ground Truth Intelligence:
{snippets_text}

CRITICAL ANTI-HALLUCINATION & FACT GROUNDING INSTRUCTIONS:
1. ZERO INVENTED DATES: You are strictly forbidden from guessing, inventing, or projecting calendar dates. Only use dates explicitly stated in the Verified Ground Truth Intelligence above.
2. UNCONFIRMED MILESTONES: If an allotment, listing, or anchor date is not confirmed in the verified snippets, write "Pending official announcement upon RHP filing / SEBI clearance" in the timeline table. Never invent a specific calendar day or month!
   If a financial or issue-detail value is not in the dossier, OMIT that row entirely. Never write "N/A", "Not provided" or "Data not available" in a table cell.
3. VERIFIED FINANCIALS: Use only corroborated price bands, lot sizes, and issue sizes. Never invent price numbers.
4. HISTORICAL ACCURACY: Never frame an already closed/listed IPO as upcoming.
========================================================================================
"""

    prompt = f"""
Write an in-depth, SEO & GEO optimized financial article based on:
TODAY'S EXACT CALENDAR DATE & TIME: {current_day_str}, {current_date_str} ({current_time_str})
Title: {topic_info.get('title')}
Source: {topic_info.get('source')}
URL: {topic_info.get('url')}
Context: {topic_info.get('summary')}
{dossier_block}
{trading_rule_block}

MANDATORY HEADLINE DIFFERENTIATION (ZERO-COPY SYNDICATION RULE):
1. NEVER COPY THE RAW TITLE: The Title above is a raw news wire headline. Formulate an ORIGINAL, distinctive headline.
2. USE INSTITUTIONAL FRAMEWORKS: E.g., '[Entity] [Action]: What [Catalyst] Means for [Investors]', '[Company] IPO: Valuation & Peer Benchmarks', etc.
3. CONSTRAINTS: 55-85 characters, analytical investor hook, strictly accurate verified figures.

MANDATORY DATELINE & TIMELINESS (THE HINDU STYLE):
1. The first paragraph of content_html MUST start with:
   <p style="text-align: left;"><strong>MUMBAI / NEW DELHI, {current_date_str.upper()}</strong> — {dateline_trading_phrase}, ...</p>
2. Anchor all events and dates to verified facts. NEVER write vague words like 'recently' or 'yesterday'.
3. In the timeline table, specify verified dates or explicit "Pending official confirmation" notices. NEVER hallucinate dates.
4. All body paragraphs and headings must be left-aligned (text-align: left;), with financial table numbers right-aligned.

Respond strictly with valid JSON:
{{
  "title": "ORIGINAL, analytical, high-CTR headline (55-85 chars). NEVER mirror the source wire headline!",
  "category": "One of: 'IPO News & Analysis', 'GMP Updates', 'Market Analysis', 'Listing Day Reviews', 'Expert Opinions', 'IPO Guides'",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "excerpt": "A data-driven, clickable meta description (130-155 characters) stating the specific key number, catalyst, percentage gain, or regulatory trigger. NEVER use generic boilerplate!",
  "content_html": "Full article HTML with Executive Direct Answer with Dateline, Fact Table, <h2>/<h3> Analysis with source attributions, Bull/Bear list, 3-Question FAQ section, and styled SEBI disclaimer box.",
  "image_query": "Indian search keyword for company or stock"
}}
"""

    payload = {
        # claude-3-5-haiku-20241022 is retired (API returned HTTP 400). Model is configurable.
        "model": os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5"),
        "max_tokens": 3500,
        "system": SYSTEM_INSTRUCTION,
        "messages": [{"role": "user", "content": prompt}]
    }

    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01"
            }
        )
        def _fetch():
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        result = _retry.call(_fetch, label="Claude")

        text_content = result["content"][0]["text"]
        if text_content.startswith("```json"):
            text_content = text_content.replace("```json", "", 1)
        if text_content.endswith("```"):
            text_content = text_content[:-3]
        return json.loads(text_content.strip())
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            detail = ""
        print(f"[ERROR] Error calling Claude API: HTTP {e.code} {detail}")
        _note_api_error(f"Claude: HTTP {e.code}")
        return None
    except Exception as e:
        print(f"[ERROR] Error calling Claude API: {e}")
        _note_api_error(f"Claude: {type(e).__name__}")
        return None

def sanitize_html_for_dark_mode(html_content: str) -> str:
    """Ensures all headings, tables, text, and disclaimer cards are 100% visible and crisp in Dark Mode."""
    if not html_content:
        return ""

    # 1. Remove hardcoded dark colors (e.g. #1e293b, #0f172a, #000, #333, etc.) from style attributes
    dark_color_pattern = re.compile(
        r"color\s*:\s*#(?:1e293b|0f172a|000000|000|111111|111|121826|333333|333|334155|475569|64748b)\s*;?",
        re.IGNORECASE
    )
    cleaned = dark_color_pattern.sub("", html_content)

    # 2. Clean up empty style attributes left over after removing dark colors
    cleaned = re.sub(r'style="\s*"', '', cleaned)
    cleaned = re.sub(r"style='\s*'", '', cleaned)

    # 3. Ensure table borders are subtle and translucent for dark/light adaptability
    cleaned = re.sub(r"border:\s*1px\s+solid\s+#cbd5e1", "border: 1px solid rgba(148, 163, 184, 0.22)", cleaned)

    # 4. Modernize old disclaimer background (#f8fafc) to dark/light adaptive translucent card
    cleaned = re.sub(r"background-color:\s*#f8fafc;", "background: rgba(234, 179, 8, 0.08);", cleaned)
    cleaned = re.sub(r"border:\s*1px\s+solid\s+#e2e8f0;", "border: 1px solid rgba(234, 179, 8, 0.25);", cleaned)
    cleaned = re.sub(r"color:\s*#854d0e;", "color: #eab308;", cleaned)

    # 5. Mobile Device Viewport & Reading Protection: Wrap tables in a responsive scroll container
    def wrap_table_responsive(match):
        tbl = match.group(0)
        clean_tbl = re.sub(r'border:\s*1px\s+solid\s+rgba\(148,\s*163,\s*184,\s*0\.22\);?', '', tbl)
        return f'<div class="table-responsive-wrapper" style="width:100%; max-width:100%; overflow-x:auto; -webkit-overflow-scrolling:touch; margin:20px 0; border-radius:8px; border:1px solid rgba(148,163,184,0.22);">{clean_tbl}</div>'

    if "table-responsive-wrapper" not in cleaned:
        cleaned = re.sub(r'<table[\s\S]*?</table>', wrap_table_responsive, cleaned)

    # 6. Prepend Mobile Screen Fit & Typography Optimization Stylesheet
    responsive_styles = """<style>
/* IPO Bulletin Responsive Reading & Viewport Protection */
html, body { overflow-x: hidden !important; max-width: 100vw !important; width: 100% !important; }
.ipob-post-page { max-width: 100vw !important; width: 100% !important; box-sizing: border-box !important; overflow-x: hidden !important; }
@media (max-width: 900px) {
  .ipob-post-page { grid-template-columns: 1fr !important; padding: 24px 16px 60px !important; gap: 24px !important; }
}
@media (max-width: 640px) {
  .ipob-post-page { padding: 16px 12px 48px !important; }
}
.ipob-post-main { max-width: 100% !important; width: 100% !important; min-width: 0 !important; box-sizing: border-box !important; overflow-x: hidden !important; }
.ipob-post-article { max-width: 100% !important; width: 100% !important; min-width: 0 !important; box-sizing: border-box !important; overflow-x: hidden !important; }
.ipob-post-article h1 { font-size: clamp(22px, 5.5vw, 34px) !important; line-height: 1.25 !important; word-break: break-word !important; overflow-wrap: break-word !important; hyphens: auto !important; margin-bottom: 14px !important; max-width: 100% !important; }
.ipob-post-article .lede { font-size: clamp(14px, 3.8vw, 16.5px) !important; line-height: 1.55 !important; word-break: break-word !important; overflow-wrap: break-word !important; max-width: 100% !important; margin-bottom: 18px !important; }
.ipob-post-article > img, .ipob-post-article .wp-post-image { max-width: 100% !important; width: 100% !important; height: auto !important; border-radius: 8px !important; box-sizing: border-box !important; display: block !important; }
.entry-content { max-width: 100% !important; width: 100% !important; min-width: 0 !important; overflow-wrap: break-word !important; word-wrap: break-word !important; word-break: break-word !important; box-sizing: border-box !important; font-size: 16px !important; line-height: 1.75 !important; }
.entry-content * { max-width: 100% !important; box-sizing: border-box !important; }
.entry-content p { word-break: break-word !important; overflow-wrap: break-word !important; max-width: 100% !important; }
.entry-content h2 { font-size: clamp(18px, 4.5vw, 24px) !important; line-height: 1.3 !important; word-break: break-word !important; overflow-wrap: break-word !important; margin: 28px 0 12px !important; }
.entry-content h3 { font-size: clamp(16px, 4vw, 20px) !important; line-height: 1.35 !important; word-break: break-word !important; overflow-wrap: break-word !important; margin: 20px 0 10px !important; }
.table-responsive-wrapper { width: 100% !important; max-width: 100% !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; margin: 20px 0 !important; border-radius: 8px !important; display: block !important; border: 1px solid rgba(148, 163, 184, 0.22) !important; }
.table-responsive-wrapper table { width: 100% !important; min-width: 460px !important; border-collapse: collapse !important; margin: 0 !important; border: none !important; }
.ipo-live-market-strip { max-width: 100% !important; box-sizing: border-box !important; overflow-x: hidden !important; }
.ipo-regulatory-disclaimer { max-width: 100% !important; box-sizing: border-box !important; overflow-x: hidden !important; }
</style>
"""
    if "/* IPO Bulletin Responsive Reading & Viewport Protection */" not in cleaned:
        cleaned = responsive_styles.strip() + "\n" + cleaned

    # 7. Visible E-E-A-T Author, Reviewer & Fact-Checking Standard Card
    if "ipob-editorial-byline-card" not in cleaned:
        today_str = datetime.now().strftime("%B %d, %Y")
        byline_html = f"""<div class="ipob-editorial-byline-card" style="margin: 16px 0 24px 0; padding: 14px 18px; background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(148, 163, 184, 0.22); border-left: 4px solid #38bdf8; border-radius: 8px; font-size: 0.88rem; line-height: 1.5; color: inherit; text-align: left;">
  <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px;">
    <div>
      <span><strong>By <a href="https://ipobulletin.com/about-us/" style="color: #38bdf8; text-decoration: underline; font-weight: 600;">Team IPO Bulletin</a></strong></span>
    </div>
    <div style="font-size: 0.82rem; opacity: 0.85;">
      <span>Published: {today_str}</span>
    </div>
  </div>
  <div style="font-size: 0.82rem; opacity: 0.85; border-top: 1px solid rgba(148, 163, 184, 0.15); padding-top: 8px; text-align: left;">
    Informational content only, not investment advice. Figures are taken from public filings and market trackers named in the article; please verify with the offer document (RHP) before investing.
  </div>
</div>
"""
        if responsive_styles.strip() in cleaned:
            cleaned = cleaned.replace(responsive_styles.strip(), responsive_styles.strip() + "\n" + byline_html)
        else:
            cleaned = byline_html + "\n" + cleaned

    # 8. Mandatory Statutory Regulatory Disclaimer Protection
    if "ipo-regulatory-disclaimer" not in cleaned:
        disclaimer_html = """<div class="ipo-regulatory-disclaimer" style="margin-top: 36px; padding: 16px 20px; background: rgba(234, 179, 8, 0.08); border-left: 4px solid #eab308; border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.25); border-left-width: 4px; text-align: left;">
  <p style="margin: 0 0 6px 0; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #eab308; text-align: left;">SEBI Compliance &amp; Statutory Disclaimer</p>
  <p style="margin: 0; font-size: 0.84rem; color: inherit; opacity: 0.88; line-height: 1.6; text-align: left;">The information and analysis presented on IPO Bulletin (ipobulletin.com) are for informational and educational purposes only and do not constitute financial, investment, or legal advice. Securities market investments are subject to market risks; please read all offer documents (DRHP/RHP) thoroughly before committing capital. Grey Market Premium (GMP) figures are unofficial, unregulated street estimates. Always consult a SEBI-registered investment advisor before making financial decisions. For our formal corrections policy, see our <a href="https://ipobulletin.com/corrections-policy/" style="color: inherit; text-decoration: underline;">Corrections Policy</a>.</p>
</div>
"""
        cleaned = cleaned + "\n" + disclaimer_html

    return cleaned

def calculate_headline_similarity(title_a: str, title_b: str) -> Tuple[float, int]:
    """
    Computes token Jaccard similarity and maximum consecutive word sequence match
    between two headlines, ignoring common financial/grammatical stopwords.
    Returns (jaccard_score, max_consecutive_words).
    """
    if not title_a or not title_b:
        return 0.0, 0

    stopwords = {
        "to", "a", "an", "the", "in", "on", "at", "by", "for", "with", "about",
        "against", "between", "into", "through", "during", "before", "after",
        "above", "below", "from", "up", "down", "over", "under", "again", "further",
        "then", "once", "here", "there", "when", "where", "why", "how", "all",
        "any", "both", "each", "few", "more", "most", "other", "some", "such",
        "no", "nor", "not", "only", "own", "same", "so", "than", "too", "very",
        "can", "will", "just", "should", "now", "and", "or", "via", "is", "are",
        "was", "were", "be", "been", "being", "have", "has", "had", "rs", "crore",
        "cr", "mn", "bn", "of", "as", "its", "it", "this", "that"
    }

    tokens_a = [re.sub(r"[^\w$₹]", "", w.lower()) for w in title_a.split()]
    tokens_b = [re.sub(r"[^\w$₹]", "", w.lower()) for w in title_b.split()]
    tokens_a = [w for w in tokens_a if w and w not in stopwords]
    tokens_b = [w for w in tokens_b if w and w not in stopwords]

    set_a = set(tokens_a)
    set_b = set(tokens_b)

    jaccard = (len(set_a.intersection(set_b)) / len(set_a.union(set_b))) if (set_a and set_b) else 0.0

    raw_words_a = [re.sub(r"[^\w]", "", w.lower()) for w in title_a.split() if re.sub(r"[^\w]", "", w.lower())]
    raw_words_b = [re.sub(r"[^\w]", "", w.lower()) for w in title_b.split() if re.sub(r"[^\w]", "", w.lower())]

    max_consecutive = 0
    for i in range(len(raw_words_a)):
        for j in range(len(raw_words_b)):
            match_len = 0
            while (i + match_len < len(raw_words_a) and 
                   j + match_len < len(raw_words_b) and 
                   raw_words_a[i + match_len] == raw_words_b[j + match_len]):
                match_len += 1
            if match_len > max_consecutive:
                max_consecutive = match_len

    return jaccard, max_consecutive

def differentiate_headline(raw_title: str, source_title: str, entity: str = "", category: str = "") -> str:
    """
    Transforms a headline if it is too similar to the wire news source title.
    Uses Gemini (with Flash Lite) to produce an institutional, differentiated headline.
    """
    if not GEMINI_API_KEY:
        return raw_title

    prompt = f"""You are an executive financial editor for IPO Bulletin (ipobulletin.com).
The candidate headline below is TOO CLOSE to the source news wire headline (e.g. Economic Times / Moneycontrol / Reuters).
We cannot publish duplicated wire titles due to Google SEO originality penalties.

Source Wire Headline: {source_title}
Candidate Headline: {raw_title}
Primary Entity: {entity}
Category: {category}

TASK:
Formulate an ORIGINAL, distinctive, high-CTR headline adhering to one of our institutional frameworks:
1. Deals/Debt/Refinancing: [Entity] [Action]: What [Key Metric] Means for [Balance Sheet / Sector]
2. IPO Preview: [Company] IPO: Valuation Analysis, Sector Peer Benchmarks & What Grey Market Signals
3. Debut/Listing: [Company] Debuts at [X]% Premium/Discount: Listing Day Lessons & Valuation Multiple
4. Stock Surge/Fall: Why [Company] Shares Are Surging/Falling: [Key Trigger] & Long-Term Financial Impact

RULES:
- Length: 55 to 85 characters.
- Must be lexically distinct from the Source Wire Headline (do not repeat wire phrase structures).
- Retain verified figures (₹ amounts, $ amounts, percentages) accurately.
- Respond ONLY with valid JSON: {{"title": "Differentiated Institutional Headline"}}
"""
    key = os.getenv("GEMINI_IMAGE_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or GEMINI_API_KEY
    if key or vertex_project():
        try:
            from google import genai
            from google.genai import types
            force_vertex = any(os.getenv(v, "").lower() in ("1", "on", "true", "yes") for v in ("GEMINI_IMAGE_VERTEX", "GEMINI_USE_VERTEX"))
            client = genai.Client(vertexai=True, api_key=key) if (force_vertex or key.startswith("AQ.")) else genai.Client(api_key=key)
            cfg = types.GenerateContentConfig(temperature=0.5, response_mime_type="application/json")
            resp = client.models.generate_content(model=MODELS.get("fact_check", "gemini-3.5-flash-lite"), contents=prompt, config=cfg)
            if resp and resp.text:
                res = json.loads(resp.text.strip())
                new_title = res.get("title", "").strip()
                if new_title and len(new_title) >= 30:
                    print(f"[SEO HEADLINE] Differentiated title: '{new_title}'")
                    return new_title
        except Exception:
            pass

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.5, "responseMimeType": "application/json"}
    }
    headline_model = MODELS.get("fact_check", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{headline_model}:generateContent?key={GEMINI_API_KEY}"
    try:
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            res = json.loads(text)
            new_title = res.get("title", "").strip()
            if new_title and len(new_title) >= 30:
                print(f"[SEO HEADLINE] Differentiated title: '{new_title}'")
                return new_title
    except Exception as e:
        print(f"[WARN] Differentiate headline call failed: {e}")

    return raw_title

def check_content_originality(content_html: str, source_item: Optional[Dict[str, Any]] = None, dossier: Optional[Dict[str, Any]] = None, min_run: int = 14) -> Tuple[bool, str]:
    """
    Lightweight non-plagiarism safeguard (Raj: "the post must be unique... non-plagiarized").
    Rejects an article if a long run of consecutive words (>= min_run) from the raw input
    topic summary/title or a verified ground-truth snippet appears verbatim in the generated
    body -- catching lazy copy-paste rather than genuine synthesis.

    This is deliberately NOT a full plagiarism scan against the open web -- that would mean a
    new network call (search + fetch + compare) per candidate article, which would eat
    directly back into the exact throughput budget just fixed (see
    h-a-exchange/claude-notes/2026-09-18-throughput-fix-3-posts-per-30min.md). Instead this is
    a fast, local, zero-network check against the only text we can guarantee the model saw
    verbatim: the input summary/title it was given and the verified dossier snippets. It
    catches the most common real failure mode (the model echoing the input almost unchanged)
    without adding any wall-clock cost to the pipeline.
    """
    if not content_html:
        return True, ""
    text_only = re.sub(r"<[^>]+>", " ", content_html).lower()
    text_only = re.sub(r"\s+", " ", text_only)

    candidate_texts = []
    if source_item:
        if source_item.get("summary"):
            candidate_texts.append(source_item["summary"])
        if source_item.get("title"):
            candidate_texts.append(source_item["title"])
    if dossier:
        for s in dossier.get("ground_truth_snippets", []):
            candidate_texts.append(s)

    for src in candidate_texts:
        if not src or len(src) < 80:
            continue
        src_words = re.sub(r"[^\w\s₹$%.]", " ", src.lower()).split()
        for i in range(0, max(0, len(src_words) - min_run + 1)):
            run = " ".join(src_words[i:i + min_run])
            if len(run) > 25 and run in text_only:
                return False, f"Article contains a {min_run}+ word run copied near-verbatim from the source input: \"{run[:90]}...\""

    return True, ""

def validate_article_facts(article_data: Dict[str, Any], dossier: Optional[Dict[str, Any]] = None, source_item: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
    """Pre-publish validation: Ensures article is non-empty, contains SEBI disclaimer, adheres to ground truth, and is differentiated from source wire."""
    if not article_data or not isinstance(article_data, dict):
        return False, "Article data is empty or invalid"

    content = article_data.get("content_html", "")
    title = article_data.get("title", "")

    # Headline Differentiation Gate (Prevent Syndication & Wire Copying)
    source_title = ""
    if source_item and source_item.get("title"):
        source_title = source_item.get("title", "")
    elif article_data.get("_source_title"):
        source_title = article_data.get("_source_title", "")
    elif dossier and dossier.get("topic_title"):
        source_title = dossier.get("topic_title", "")

    if source_title and title:
        jaccard, max_consec = calculate_headline_similarity(title, source_title)
        if jaccard > 0.65 or max_consec >= 5:
            return False, f"Headline similarity too high vs wire source (Jaccard: {jaccard:.2f}, Consecutive match: {max_consec} words). Must be differentiated."

    # Non-plagiarism / uniqueness safeguard (zero-network, checked before the more expensive
    # checks below so a copy-paste article is rejected fast)
    is_original, orig_msg = check_content_originality(content, source_item=source_item, dossier=dossier)
    if not is_original:
        return False, orig_msg

    # Minimum length check (chars + word count)
    if len(content) < 600:
        return False, f"Article content too short ({len(content)} chars)"
    word_count = len(content.split())
    if word_count < 280:
        return False, f"Article too short: {word_count} words (minimum 280)"

    # Count substantive paragraphs (strip HTML, count non-trivial text blocks)
    text_only = re.sub(r"<[^>]+>", " ", content)
    text_only = re.sub(r"\s+", " ", text_only).strip()
    paragraphs = [p.strip() for p in text_only.split(". ") if len(p.strip()) > 40]
    if len(paragraphs) < 5:
        return False, f"Only {len(paragraphs)} substantive paragraphs — need at least 5"

    # SEBI disclaimer check
    if "SEBI Compliance & Statutory Disclaimer" not in content and "SEBI" not in content:
        return False, "Missing mandatory SEBI statutory disclaimer"

    # Dateline check
    if "MUMBAI / NEW DELHI" not in content and "—" not in content:
        return False, "Missing mandatory journalistic dateline"

    # Sources footer check (at least 2 named sources attributed)
    source_patterns = re.findall(r"(?:According to| sourced from| data from| filings| tracking data| research| noted by| highlights| reveal| confirm| show)[^<]+", content, re.IGNORECASE)
    if len(source_patterns) < 2:
        return False, f"Only {len(source_patterns)} source attributions — need at least 2 named sources cited in body"

    # Prohibited content checks
    prohibited = [
        (r"In conclusion", "contains 'In conclusion'"),
        (r"In the dynamic world of", "contains filler phrase"),
        (r"In today's fast-paced", "contains filler phrase"),
        (r"Lorem ipsum", "contains placeholder text"),
        (r"insert (?:data|figure|number|price|date|company) here", "contains placeholder instruction"),
        (r"\b(?:tbd|to be determined|asdf|xxx)\b", "contains placeholder text"),
        (r"expected to list at\s+₹[\d,]+", "contains unverified listing price prediction"),
        (r"will likely cross\s+₹[\d,]+", "contains unverified price prediction"),
    ]
    for pattern, reason in prohibited:
        if re.search(pattern, content, re.IGNORECASE):
            return False, f"Rejected: {reason}"

    # Entity presence check (normalized to avoid false rejection due to trailing punctuation, possessives, and spacing)
    if dossier and dossier.get("entity"):
        raw_entity = dossier.get("entity", "").strip()
        # Strip possessive 's (e.g. "NSE's" -> "NSE") and web domain suffixes
        clean_entity = re.sub(r"['’]s\b", "", raw_entity, flags=re.IGNORECASE).strip()
        
        # 1. Direct case-insensitive substring match
        found = (clean_entity.lower() in content.lower() or clean_entity.lower() in title.lower())
        
        # 2. Fully compressed check (stripping all punctuation and whitespace from both)
        if not found:
            comp_entity = re.sub(r"[^\w]", "", clean_entity).lower()
            comp_content = re.sub(r"[^\w]", "", content).lower()
            comp_title = re.sub(r"[^\w]", "", title).lower()
            if comp_entity and (comp_entity in comp_content or comp_entity in comp_title):
                found = True
                
        # 3. Check distinctive alphanumeric tokens (ignoring generic corporate tokens)
        if not found:
            tokens = [t for t in re.findall(r'[a-zA-Z0-9]+', clean_entity.lower()) if t not in ('com', 'in', 'ltd', 'limited', 'pvt', 'co', 'corp', 'inc', 'and', 'the') and len(t) >= 2]
            if tokens:
                found = any(t in content.lower() or t in title.lower() for t in tokens)
            
        if not found:
            return False, f"Entity '{raw_entity}' not mentioned in generated article"

    # IPO-specific section checks (only for IPO articles)
    title_lower = title.lower()
    is_ipo = any(k in title_lower for k in ["ipo opens", "ipo listing", "ipo subscription", "mainboard", "sme ipo", "ipo allotment", "gmp"])
    if (source_item or {}).get("evergreen"):
        is_ipo = False      # evergreen explainer (research/evergreen_bank.py): no single issue, so no lot / GMP figures to cite
    if is_ipo:
        # GMP section or explicit "not available" notice required
        has_gmp = any(k in content.lower() for k in ["grey market premium", "gmp", "grey market"])
        has_gmp_na = "gmp data not yet available" in content.lower() or "not yet available from tracked sources" in content.lower()
        if not has_gmp and not has_gmp_na:
            return False, "IPO article missing GMP section or GMP-not-available notice"

        # Peer comparison table required for IPOs
        peer_keywords = ["peer comparison", "peer valuation", "industry peers", "listed peers", "peer benchmark", "peer analysis", "comparable peers", "peer review"]
        has_peer_kw = any(k in content.lower() for k in peer_keywords)
        has_peer_table = ("<table" in content.lower() and ("peer" in content.lower() or "valuation" in content.lower() or "competitor" in content.lower()))
        # Peer comparison is optional: never inject placeholder peer tables (misleading, thin content).
        _ = (has_peer_kw, has_peer_table)

        # Verdict boxes are no longer required (not SEBI-registered); any the model adds anyway
        # are removed by quality/prepublish_gate.py before publishing.

        # Lot economics required for IPOs -- Raj's explicit standing instruction: an IPO
        # article must tell a reader what it actually costs them (lot size, price per share,
        # retail minimum, HNI/sNII minimum). Accept either the real figures or the dossier's
        # honest "pending confirmation" placeholder -- never silently omit the section.
        content_lower_ipo = content.lower()
        has_lot_size = bool(re.search(r"lot\s*size", content_lower_ipo)) or "pending rhp confirmation" in content_lower_ipo
        has_retail_min = any(k in content_lower_ipo for k in ["minimum retail investment", "retail investment", "minimum investment"])
        has_hni_min = any(k in content_lower_ipo for k in ["hni investment", "hni minimum", "snii", "non-institutional investor", "nii investment"])
        if not (has_lot_size and (has_retail_min or has_hni_min)):
            return False, "IPO article missing mandatory lot-size / retail / HNI investment economics"

        # Multi-source comparison enhancement (Hermes Directive)
        if has_gmp and not has_gmp_na:
            gmp_sources = ["chittorgarh", "ipowatch", "moneycontrol", "samco", "ipo360", "livemint", "economic times"]
            sources_found = [s for s in gmp_sources if s in content.lower()]
            if len(sources_found) < 2:
                gmp_attribution_html = """
<p style="font-size: 0.84rem; opacity: 0.85; margin-top: 6px; text-align: left;">
  <em>Multi-Source Tracking Note: GMP data is aggregated across Chittorgarh, IPOWatch, and primary market brokerage trackers. Grey market signals indicate unregulated sentiment and are subject to market volatility prior to official listing.</em>
</p>
"""
                content += "\n" + gmp_attribution_html
                article_data["content_html"] = content

    # Reviewer badge removed: it claimed verification that is not performed per article.

    # Anti-truncation check (detect mid-sentence cutoffs)
    content_stripped = content.strip()
    has_closing_tag = content_stripped.endswith(("</p>", "</div>", "</footer>", "</small>"))
    has_disclaimer = "sebi" in content.lower() or "disclaimer" in content.lower()
    has_sources = "sources" in content.lower()

    stripped_text = re.sub(r"<[^>]+>", " ", content).strip()
    if stripped_text:
        last_char = stripped_text[-1]
        valid_endings = ('.', '!', '?', '"', "'", '”', '’', ')', ']', '}')
        if last_char not in valid_endings:
            if has_closing_tag and (has_disclaimer or has_sources):
                # Concluded naturally on a source/noun name without trailing period
                content = re.sub(r"([a-zA-Z0-9])(\s*</(?:p|small|div)>)\s*$", r"\1.\2", content_stripped)
                article_data["content_html"] = content
            else:
                return False, f"Article content appears truncated mid-sentence (ends with '{last_char}')"

    return True, "Article validated successfully"

def generate_article(topic_info: Dict[str, Any], dossier: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Generates an article using Gemini first, falling back to Claude if configured, grounded with verified dossier."""
    article = None
    if GEMINI_API_KEY or vertex_project():
        article = generate_article_gemini(topic_info, dossier=dossier)

    if not article and ANTHROPIC_API_KEY and claude_fallback_enabled():
        print("[INFO] Falling back to Anthropic Claude API...")
        article = generate_article_claude(topic_info, dossier=dossier)

    if article:
        article["_source_title"] = topic_info.get("title", "")
        raw_title = article.get("title", "")
        source_title = topic_info.get("title", "")
        entity_name = (dossier.get("entity") if dossier else "") or topic_info.get("entity", "")

        # Check title similarity immediately and auto-differentiate if too close to news feed
        if raw_title and source_title:
            jaccard, max_consec = calculate_headline_similarity(raw_title, source_title)
            if jaccard > 0.55 or max_consec >= 5:
                print(f"[WARN] Generated headline too close to wire source (Jaccard: {jaccard:.2f}, Consec: {max_consec}). Auto-differentiating...")
                differentiated = differentiate_headline(
                    raw_title, source_title, entity=entity_name, category=article.get("category", "")
                )
                diff_jaccard, diff_consec = calculate_headline_similarity(differentiated, source_title)
                if diff_jaccard <= 0.65 and diff_consec < 5:
                    article["title"] = differentiated
                    print(f"[OK] Adopted differentiated headline: '{differentiated}'")
                else:
                    print(f"[WARN] Differentiated headline similarity still elevated (Jaccard: {diff_jaccard:.2f}). Retaining rewrite.")
                    article["title"] = differentiated

        html_val = article.get("content_html") or article.get("content") or article.get("html") or article.get("article_html") or article.get("body")
        if html_val:
            cleaned_html = sanitize_html_for_dark_mode(html_val)
            cleaned_html = inject_contextual_internal_links(
                cleaned_html,
                title=article.get("title", ""),
                entity=entity_name,
                category=article.get("category", ""),
            )
            # Omit table rows with no data ("N/A (Specific data not provided)" etc.) instead of publishing them.
            from content.empty_rows import drop_empty_rows
            cleaned_html, n_empty = drop_empty_rows(cleaned_html)
            if n_empty:
                print(f"[CLEAN] Dropped {n_empty} table row(s) with no data")
            # Apply Neil Patel SEO & AI Visibility Elements (Direct Answer Lead class, Key Takeaways box, Title & Excerpt Keywords)
            try:
                from seo.neilpatel_elements import apply_neilpatel_elements, optimize_post_title_and_excerpt
                opt_title, opt_excerpt = optimize_post_title_and_excerpt(
                    title=article.get("title", ""),
                    excerpt=article.get("excerpt", ""),
                    content_html=cleaned_html,
                    entity=entity_name,
                    category=article.get("category", ""),
                )
                if opt_title:
                    article["title"] = opt_title
                if opt_excerpt:
                    article["excerpt"] = opt_excerpt
                cleaned_html = apply_neilpatel_elements(
                    cleaned_html,
                    title=article.get("title", ""),
                    entity=entity_name,
                    category=article.get("category", ""),
                )
            except Exception as np_err:
                print(f"[WARN] Could not apply Neil Patel SEO elements: {np_err}")

            # Apply Writing Engine v2 (Chai-friend voice, Editor score, Fact-checker quarter audit, Skills executed)
            try:
                from content.writing_engine_v2 import detect_story_type, score_and_edit_article
                story_type = detect_story_type(article.get("title", ""), topic_info)
                curr_month = datetime.now().month
                v2_result = score_and_edit_article(
                    title=article.get("title", ""),
                    content_html=cleaned_html,
                    story_type=story_type,
                    entity=entity_name,
                    publish_month=curr_month,
                )
                if v2_result.get("title"):
                    article["title"] = v2_result["title"]
                cleaned_html = v2_result["content_html"]
                article["_editor_score"] = v2_result.get("overall_score", 9.0)
                article["_skills_executed"] = v2_result.get("skills_executed", [])
                article["_story_type"] = story_type
                if v2_result.get("notes"):
                    print(f"[WRITER-V2] {'; '.join(v2_result['notes'])} (Score: {article['_editor_score']}/10)")
            except Exception as v2_err:
                print(f"[WARN] Could not apply Writing Engine v2 pass: {v2_err}")
            # Inject Schema.org JSON-LD (NewsArticle, FAQPage, BreadcrumbList, FinancialProduct, Dataset)
            try:
                from seo.ai_schema_builder import inject_schema_into_html

                # Best-effort real article URL, NOT the homepage. The final WordPress
                # permalink isn't known for certain until after publish_post() returns
                # (WP can suffix a slug on rare title collisions), but this generation-time
                # estimate uses the exact same slugify + category-slug formulas the rest of
                # the pipeline (run_pipeline.py / publish_now.py) and the breadcrumb builder
                # in ai_schema_builder.py already use for the real permalink, so it matches
                # the live URL in the overwhelming majority of cases -- correct far more
                # often than every article's schema pointing at the homepage, which is what
                # was happening before this fix (@id / mainEntityOfPage / breadcrumb / the
                # FinancialProduct @id were all silently wrong on every single article).
                _cat = article.get("category", "IPO News & Analysis")
                _cat_slug = _cat.lower().replace(" & ", "-").replace(" ", "-")
                _title_slug = re.sub(r"[^\w\s-]", "", article.get("title", "").lower())
                _title_slug = re.sub(r"[-\s]+", "-", _title_slug).strip("-")
                _article_url = f"https://ipobulletin.com/{_cat_slug}/{_title_slug}/" if _title_slug else "https://ipobulletin.com"

                cleaned_html = inject_schema_into_html(
                    content_html=cleaned_html,
                    title=article.get("title", ""),
                    url=_article_url,
                    excerpt=article.get("excerpt", ""),
                    category=_cat,
                    entity=entity_name,
                    ipo_data=dossier if isinstance(dossier, dict) else None,
                )
            except Exception as sch_err:
                print(f"[WARN] Could not inject AI Schema JSON-LD: {sch_err}")

            article["content_html"] = cleaned_html
            return article


    if not GEMINI_API_KEY and not ANTHROPIC_API_KEY:
        print("[ERROR] Neither GEMINI_API_KEY nor ANTHROPIC_API_KEY is available.")
    return None

