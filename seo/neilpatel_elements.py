"""Neil Patel SEO, GEO & AI Visibility Element Engine (`seo/neilpatel_elements.py`).

Implements the 8 concrete on-page and structured-data elements modeled on
Neil Patel (neilpatel.com / NP Digital) for IPO Bulletin (ipobulletin.com):

1. Element 1 — `ensure_key_takeaways_box`: Executive Key Takeaways Callout Box
   (`<div class="ipo-key-takeaways">`) for reader dwell time and AI Overview extraction.
2. Element 2 — `ensure_direct_answer_passage`: GEO Atomic Direct-Answer Lead
   (`<p class="ipo-direct-answer">`) for Speakable and 40–75 word AI citations.
3. Element 3 — `extract_structured_datasets`: Original Data & Comparison Table Schema
   (`Dataset` nodes in JSON-LD `@graph`, leveraging NP Digital's 82% / 76% AI citation finding).
4. Element 4 — `audit_conversational_headings`: AEO 6–10 Word Question Subheadings
   followed by direct factual answer paragraphs.
5. Element 5 — `extract_primary_citations`: Machine-Validated Authority & Primary Source
   Citations (`citation` URLs and corroborated institutional `mentions` for `NewsArticle`).
6. Element 6 — `extract_defined_terms`: Inline Financial Glossary & `DefinedTerm` entities
   (`RHP`, `DRHP`, `OFS`, `Fresh Issue`, `QIB`, `sNII`, `bNII`, `ASBA`, `T+3`, `RoNW`).
7. Element 7 — `build_pillar_spoke_links`: Topic Cluster Pillar-Spoke Internal Link Matrix
   connecting spoke articles to `/ipo-calendar/`, `/open-ipos/`, `/gmp-updates/`,
   `/check-allotment/`, `/listed-ipos/`, and `/upcoming-ipos/`.
8. Element 8 — `score_neilpatel_elements` & `apply_neilpatel_elements`: End-to-end
   post-processor and 100-point SEO & AI Visibility Auditor.
"""

import html
import re
from typing import Any, Dict, List, Optional, Tuple


PRIMARY_AUTHORITY_DOMAINS = (
    ("nseindia.com", "National Stock Exchange of India (NSE)", "https://www.nseindia.com"),
    ("bseindia.com", "BSE Limited (Bombay Stock Exchange)", "https://www.bseindia.com"),
    ("sebi.gov.in", "Securities and Exchange Board of India (SEBI)", "https://www.sebi.gov.in"),
    ("rbi.org.in", "Reserve Bank of India (RBI)", "https://www.rbi.org.in"),
    ("sec.gov", "U.S. Securities and Exchange Commission (SEC)", "https://www.sec.gov"),
    ("londonstockexchange.com", "London Stock Exchange (LSE)", "https://www.londonstockexchange.com"),
)

NAMED_MARKET_SOURCES = (
    ("Chittorgarh", "https://www.chittorgarh.com"),
    ("IPOWatch", "https://ipowatch.in"),
    ("Screener.in", "https://www.screener.in"),
    ("Trendlyne", "https://trendlyne.com"),
    ("NSE India", "https://www.nseindia.com"),
    ("BSE India", "https://www.bseindia.com"),
    ("SEBI", "https://www.sebi.gov.in"),
    ("Moneycontrol", "https://www.moneycontrol.com"),
    ("Livemint", "https://www.livemint.com"),
    ("Economic Times", "https://economictimes.indiatimes.com"),
)

FINANCIAL_GLOSSARY_TERMS = (
    ("RHP", "Red Herring Prospectus (RHP)", "Preliminary IPO offer document filed with SEBI containing issue details and price band, excluding final issue price or quantity."),
    ("DRHP", "Draft Red Herring Prospectus (DRHP)", "Initial draft offer document submitted to SEBI and stock exchanges for regulatory review and public comments before an IPO."),
    ("OFS", "Offer for Sale (OFS)", "Secondary share sale component in an IPO where existing promoters or shareholders sell their stake; proceeds go to selling shareholders rather than the company."),
    ("Fresh Issue", "Fresh Issue of Equity Shares", "Primary share issuance in an IPO where new shares are created and sold; proceeds go directly to the company for capital expenditure, debt repayment, or working capital."),
    ("QIB", "Qualified Institutional Buyers (QIB)", "SEBI-registered institutional investors including mutual funds, foreign portfolio investors (FPIs), banks, and insurance companies."),
    ("sNII", "Small Non-Institutional Investors (sNII)", "High-net-worth individual (HNI) IPO bidding category for applications between ₹2 lakh and ₹10 lakh."),
    ("bNII", "Big Non-Institutional Investors (bNII)", "High-net-worth individual (HNI) IPO bidding category for applications exceeding ₹10 lakh."),
    ("ASBA", "Application Supported by Blocked Amount (ASBA)", "SEBI-mandated IPO application mechanism that blocks bid funds in the applicant's bank account until allotment is finalized."),
    ("GMP", "Grey Market Premium (GMP)", "Unofficial, unregulated over-the-counter premium at which IPO shares trade prior to official exchange listing on BSE or NSE."),
    ("RoNW", "Return on Net Worth (RoNW)", "Profitability ratio calculated as Profit After Tax (PAT) divided by shareholders' net worth, measuring capital efficiency."),
    ("T+3", "T+3 Listing Timeline", "SEBI-mandated primary market settlement schedule requiring IPO shares to list on stock exchanges within three business days after bidding closes."),
)


def _strip_tags(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


# ==============================================================================
# ELEMENT 2: GEO Atomic Direct-Answer Lead (`class="ipo-direct-answer"`)
# ==============================================================================
def ensure_direct_answer_passage(content_html: str) -> str:
    """Ensures the opening lead paragraph carries `class="ipo-direct-answer"` for
    SpeakableSpecification and Generative AI passage extraction."""
    if not content_html or "ipo-direct-answer" in content_html:
        return content_html

    def _tag_first_p(match: re.Match) -> str:
        attrs = match.group(1) or ""
        if "class=" in attrs.lower():
            return re.sub(
                r'class=(["\'])(.*?)\1',
                r'class=\1\2 ipo-direct-answer\1',
                match.group(0),
                count=1,
                flags=re.IGNORECASE,
            )
        return f'<p class="ipo-direct-answer"{attrs}>'

    return re.sub(r"<p(\s[^>]*)?>", _tag_first_p, content_html, count=1, flags=re.IGNORECASE)


# ==============================================================================
# ELEMENT 1: Executive Key Takeaways Callout Box (`<div class="ipo-key-takeaways">`)
# ==============================================================================
def _extract_table_kv_pairs(content_html: str, max_pairs: int = 4) -> List[Tuple[str, str]]:
    """Extracts clean (Label, Value) pairs from HTML <table> rows in the article."""
    pairs: List[Tuple[str, str]] = []
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", content_html or "", flags=re.DOTALL | re.IGNORECASE)
    for row in rows:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.DOTALL | re.IGNORECASE)
        if len(cells) >= 2:
            k = _strip_tags(cells[0]).strip(" :-")
            v = _strip_tags(cells[1]).strip()
            if k and v and len(k) <= 60 and len(v) <= 100 and k.lower() not in ("milestone", "parameter", "event / catalyst milestone"):
                pairs.append((k, v))
                if len(pairs) >= max_pairs:
                    break
    return pairs


def ensure_key_takeaways_box(content_html: str, title: str = "", entity: str = "") -> str:
    """Ensures the article contains a 3-bullet `<div class="ipo-key-takeaways">` box
    right after the opening dateline paragraph. Uses ONLY facts already present in
    the article HTML (zero hallucination)."""
    if not content_html:
        return content_html
    if "ipo-key-takeaways" in content_html or "Key Takeaways at a Glance" in content_html:
        return content_html

    first_p_match = re.search(r"<p[^>]*>.*?</p>", content_html, flags=re.DOTALL | re.IGNORECASE)
    if not first_p_match:
        return content_html

    bullets: List[str] = []

    # 1. Lead sentence summary from opening dateline paragraph
    lead_text = _strip_tags(first_p_match.group(0))
    lead_clean = re.sub(r"^[A-Z\s/,0-9]+\s*[—\-–]\s*", "", lead_text).strip()
    if lead_clean:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", lead_clean) if len(s.strip()) > 25]
        if sentences:
            s0 = sentences[0] if sentences[0].endswith(".") else sentences[0] + "."
            bullets.append(f"<li><strong>Core Update:</strong> {html.escape(s0)}</li>")

    # 2. Extract verified metrics from tables if present
    kv_pairs = _extract_table_kv_pairs(content_html, max_pairs=4)
    if len(kv_pairs) >= 2:
        pair_str_1 = "; ".join(f"{html.escape(k)}: {html.escape(v)}" for k, v in kv_pairs[:2])
        bullets.append(f"<li><strong>Key Confirmed Metrics:</strong> {pair_str_1}.</li>")
    if len(kv_pairs) >= 4:
        pair_str_2 = "; ".join(f"{html.escape(k)}: {html.escape(v)}" for k, v in kv_pairs[2:4])
        bullets.append(f"<li><strong>Additional Schedule &amp; Lot Details:</strong> {pair_str_2}.</li>")

    # 3. Fallback to additional factual sentences from body paragraphs if needed
    if len(bullets) < 3:
        all_p = re.findall(r"<p[^>]*>(.*?)</p>", content_html, flags=re.DOTALL | re.IGNORECASE)
        for p_raw in all_p[1:6]:
            p_txt = _strip_tags(p_raw)
            if len(p_txt) > 45 and "sebi compliance" not in p_txt.lower() and "sources referenced" not in p_txt.lower():
                first_sent = re.split(r"(?<=[.!?])\s+", p_txt)[0].strip()
                if len(first_sent) > 30:
                    if not first_sent.endswith("."):
                        first_sent += "."
                    bullets.append(f"<li><strong>Market &amp; Filing Context:</strong> {html.escape(first_sent)}</li>")
                if len(bullets) >= 3:
                    break

    if len(bullets) < 2:
        return content_html

    bullets_html = "\n    ".join(bullets[:3])
    takeaways_box = (
        '\n<div class="ipo-key-takeaways" style="margin: 18px 0 24px 0; padding: 16px 20px; '
        'background: rgba(56, 189, 248, 0.07); border-left: 4px solid #0284c7; border-radius: 6px; '
        'border: 1px solid rgba(56, 189, 248, 0.22); border-left-width: 4px; text-align: left;">\n'
        '  <p style="margin: 0 0 8px 0; font-size: 0.86rem; font-weight: 700; text-transform: uppercase; '
        'letter-spacing: 0.05em; color: #38bdf8; text-align: left;">Key Takeaways at a Glance</p>\n'
        '  <ul style="margin: 0; padding-left: 18px; font-size: 0.92rem; color: inherit; line-height: 1.6; text-align: left;">\n'
        f"    {bullets_html}\n"
        "  </ul>\n"
        "</div>\n"
    )

    insert_pos = first_p_match.end()
    return content_html[:insert_pos] + takeaways_box + content_html[insert_pos:]


# ==============================================================================
# ELEMENT 3: Original Data & Comparison Table Schema (`Dataset`)
# ==============================================================================
def extract_structured_datasets(
    content_html: str,
    title: str,
    url: str,
    entity: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Extracts HTML `<table>` data from the article and builds Schema.org `Dataset`
    nodes so Google Dataset Search and LLMs index IPO Bulletin's verified tables."""
    if not content_html or "<table" not in content_html.lower():
        return []

    tables = re.findall(r"<table[^>]*>(.*?)</table>", content_html, flags=re.DOTALL | re.IGNORECASE)
    if not tables:
        return []

    datasets: List[Dict[str, Any]] = []
    subject = entity or (title.split(":")[0].strip() if ":" in title else title[:50])

    for idx, tbl_html in enumerate(tables[:3], start=1):
        headers = [
            _strip_tags(th)
            for th in re.findall(r"<th[^>]*>(.*?)</th>", tbl_html, flags=re.DOTALL | re.IGNORECASE)
            if _strip_tags(th)
        ]
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tbl_html, flags=re.DOTALL | re.IGNORECASE)
        variables: List[str] = []
        for r in rows:
            tds = re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.DOTALL | re.IGNORECASE)
            if len(tds) >= 2:
                k = _strip_tags(tds[0])
                v = _strip_tags(tds[1])
                if k and v:
                    variables.append(f"{k}: {v}")

        if not variables:
            continue

        is_timeline = any("date" in h.lower() or "milestone" in h.lower() for h in headers)
        is_peer = any("peer" in h.lower() or "p/e" in h.lower() for h in headers)
        if is_timeline:
            ds_name = f"{subject} — Confirmed Schedule & Key Dates"
        elif is_peer:
            ds_name = f"{subject} — Sector Peer Valuation Comparison"
        else:
            ds_name = f"{subject} — Key Issue Parameters & Lot Economics (Table {idx})"

        ds_desc = (
            f"Structured financial table for {subject} compiled by IPO Bulletin from official exchange and regulatory filings: "
            + "; ".join(variables[:6])
        )
        datasets.append({
            "@type": "Dataset",
            "@id": f"{url}#dataset-{idx}",
            "name": ds_name[:110],
            "description": ds_desc[:350],
            "url": url,
            "isAccessibleForFree": True,
            "license": "https://ipobulletin.com/terms-and-conditions/",
            "creator": {
                "@type": "Organization",
                "name": "IPO Bulletin",
                "url": "https://ipobulletin.com",
            },
            "variableMeasured": [k.split(":")[0].strip() for k in variables[:8]],
        })

    return datasets


# ==============================================================================
# ELEMENT 4: AEO Conversational Question Subheadings (6–10 Words)
# ==============================================================================
def audit_conversational_headings(content_html: str) -> Dict[str, Any]:
    """Audits `<h2>` and `<h3>` headings for conversational question phrasing (AEO)."""
    h2s = [_strip_tags(h) for h in re.findall(r"<h2[^>]*>(.*?)</h2>", content_html or "", flags=re.DOTALL | re.IGNORECASE)]
    h3s = [_strip_tags(h) for h in re.findall(r"<h3[^>]*>(.*?)</h3>", content_html or "", flags=re.DOTALL | re.IGNORECASE)]
    question_headings = [h for h in (h2s + h3s) if h.endswith("?")]
    optimal_questions = [h for h in question_headings if 5 <= len(h.split()) <= 15]
    return {
        "h2_count": len(h2s),
        "h3_count": len(h3s),
        "question_headings": question_headings,
        "optimal_length_questions": optimal_questions,
        "passed": len(question_headings) >= 3,
    }


# ==============================================================================
# ELEMENT 5: Machine-Validated Authority & Primary Source Citations
# ==============================================================================
def extract_primary_citations(content_html: str) -> Dict[str, Any]:
    """Extracts official primary regulatory URLs (`citation`) and corroborated market
    entities (`mentions`) from article HTML for `NewsArticle` JSON-LD."""
    if not content_html:
        return {"citations": [], "mentions": []}

    hrefs = re.findall(r'href=["\'](https?://[^"\']+)["\']', content_html, flags=re.IGNORECASE)
    citations: List[str] = []
    mentions: List[Dict[str, str]] = []
    seen_urls = set()
    seen_names = set()

    for href in hrefs:
        if "ipobulletin.com" in href.lower():
            continue
        if href not in seen_urls:
            seen_urls.add(href)
            citations.append(href)

    content_lower = content_html.lower()
    for domain, org_name, canonical_url in PRIMARY_AUTHORITY_DOMAINS:
        if domain in content_lower:
            if canonical_url not in seen_urls and not any(domain in u.lower() for u in citations):
                seen_urls.add(canonical_url)
                citations.append(canonical_url)
            if org_name not in seen_names:
                seen_names.add(org_name)
                mentions.append({"@type": "Organization", "name": org_name, "url": canonical_url})

    for src_name, src_url in NAMED_MARKET_SOURCES:
        if src_name.lower() in content_lower and src_name not in seen_names:
            seen_names.add(src_name)
            mentions.append({"@type": "Organization", "name": src_name, "url": src_url})

    return {
        "citations": citations[:8],
        "mentions": mentions[:8],
    }


# ==============================================================================
# ELEMENT 6: Inline Financial Glossary & Defined Terms (`DefinedTerm`)
# ==============================================================================
def extract_defined_terms(content_html: str) -> List[Dict[str, Any]]:
    """Extracts primary-market financial terms present in the article so LLMs and
    schema crawlers can map domain terminology."""
    if not content_html:
        return []
    text = _strip_tags(content_html)
    found_terms: List[Dict[str, Any]] = []
    for code, full_name, definition in FINANCIAL_GLOSSARY_TERMS:
        pattern = rf"\b{re.escape(code)}\b"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found_terms.append({
                "@type": "DefinedTerm",
                "termCode": code,
                "name": full_name,
                "description": definition,
            })
    return found_terms[:10]


# ==============================================================================
# ELEMENT 7: Topic Cluster Pillar-Spoke Internal Link Matrix
# ==============================================================================
def build_pillar_spoke_links(entity: str = "", category: str = "", title: str = "") -> List[Dict[str, str]]:
    """Returns the optimal Pillar Hub internal links for a given article topic."""
    combined = f"{title} {category} {entity}".lower()
    is_ipo = any(k in combined for k in ("ipo", "gmp", "drhp", "rhp", "allotment", "subscription", "SME", "sme"))
    if is_ipo:
        return [
            {"anchor": "live IPO calendar and bidding schedule", "url": "https://ipobulletin.com/ipo-calendar/"},
            {"anchor": "open and upcoming IPO subscription tracker", "url": "https://ipobulletin.com/open-ipos/"},
            {"anchor": "IPO Grey Market Premium (GMP) tracker", "url": "https://ipobulletin.com/gmp-updates/"},
            {"anchor": "IPO allotment status verification hub", "url": "https://ipobulletin.com/check-allotment/"},
            {"anchor": "upcoming mainboard and SME IPO pipeline", "url": "https://ipobulletin.com/upcoming-ipos/"},
        ]
    return [
        {"anchor": "recent IPO listing performance tracker", "url": "https://ipobulletin.com/listed-ipos/"},
        {"anchor": "Indian market indices dashboard", "url": "https://ipobulletin.com/indian-indices/"},
        {"anchor": "live IPO calendar and primary market schedule", "url": "https://ipobulletin.com/ipo-calendar/"},
        {"anchor": "open IPO subscription tracker", "url": "https://ipobulletin.com/open-ipos/"},
    ]


# ==============================================================================
# ELEMENT 8: High-Intent Title/Excerpt Optimizer, Post-Processor & 100-Point Scorer
# ==============================================================================
HIGH_INTENT_IPO_MODIFIERS = (
    "price band", "gmp", "grey market", "lot size", "issue size", "dates", "open date",
    "subscription", "allotment", "listing", "drhp", "rhp", "valuation", "p/e",
)

HIGH_INTENT_STOCK_MODIFIERS = (
    "share price", "stock", "q1", "q2", "q3", "q4", "results", "earnings", "profit",
    "revenue", "dividend", "order book", "valuation", "p/e", "nse", "bse", "sebi",
)

LOW_VOLUME_FILLER_PHRASES = (
    (r"(?:,\s*|\s+&\s+|\s+and\s+)Market Entry\b", ", Issue Dates, Price Band & GMP"),
    (r"\bMarket Entry\b", "Issue Dates, Price Band & GMP"),
    (r"(?:,\s*|\s+&\s+|\s+and\s+)Market Opportunity\b", ", Issue Size, Dates & Financials"),
    (r"\bMarket Opportunity\b", "Issue Size, Dates & Financials"),
    (r"(?:,\s*|\s+&\s+|\s+and\s+)Strategic Shifts\b", " & Financial Impact"),
    (r"\bStrategic Shifts\b", "Valuation & Financial Impact"),
    (r"\s+Signals Investor Confidence\b", ", Issue Size, Valuation & IPO Details"),
    (r"\s+Targets Co-Generation Growth\s*(?:&|and|&#038;)\s*Efficiency\b", " — JV Stake, Share Price & Capex Impact"),
    (r"\bSEBI Nod\b", "SEBI DRHP Approval"),
)


def optimize_post_title_and_excerpt(
    title: str,
    excerpt: str,
    content_html: str = "",
    entity: str = "",
    category: str = "",
) -> Tuple[str, str]:
    """Optimizes a post's title and meta excerpt so every word uses high-search-volume
    investor keywords (Price Band, Issue Dates, Lot Size, GMP, DRHP/RHP, Subscription,
    Allotment, Share Price, Valuation) rather than low-volume abstract filler.
    
    Protects against:
    - Comma-splitting on formatted numbers (e.g. ₹1,450 Cr -> ₹1,)
    - Appending IPO issue modifiers on educational guides, evergreen explainers, or market overviews
    - Prepending Share Price & News on multi-company comparisons
    - Appending modifiers whose factual values do not exist in the article content
    """
    orig_title = (title or "").strip()
    opt_title = orig_title
    opt_excerpt = (excerpt or "").strip()
    content_lower = (content_html or "").lower()
    cat_lower = (category or "").lower()
    prefix = opt_title.split(":", 1)[0].strip() if ":" in opt_title else opt_title

    # 1. Identify content classification
    is_evergreen_or_guide = (
        any(g in cat_lower for g in ("guide", "education", "glossary", "tutorial", "feature", "editorial", "market analysis", "opinions"))
        or any(g in opt_title.lower() for g in ("how to", "what is", "explained", "explaining", "understanding", "mechanics", "checklist", "difference between", "asba", "kostak", "sauda", "grey market basics", "lock-in rules", "lock-in expiry", "demat", "unblocking"))
    )

    is_multi_entity = (
        any(sep in entity for sep in (" & ", " and ", ", ", " vs "))
        or any(sep in prefix for sep in (" & ", " and ", ", ", " vs "))
    )

    is_single_company_ipo = (
        not is_evergreen_or_guide
        and not is_multi_entity
        and (
            "ipo" in cat_lower
            or "ipo" in opt_title.lower()
            or (entity and "ipo" in entity.lower())
        )
    )

    # 2. Replace known zero-search-volume abstract phrases in title
    for pattern, replacement in LOW_VOLUME_FILLER_PHRASES:
        # Only apply IPO filler replacements if post is an IPO article
        if not is_single_company_ipo and "Issue Dates" in replacement:
            continue
        opt_title = re.sub(pattern, replacement, opt_title, flags=re.IGNORECASE)

    # Deduplicate any accidental repeated word around '&'
    opt_title = re.sub(r"\b(\w+)\s*&\s*\1\b", r"\1", opt_title, flags=re.IGNORECASE)

    # 3. Ensure single-company IPO titles carry at least 2 high-intent search modifiers
    # ONLY when the post is about one specific IPO company AND values exist in content
    if is_single_company_ipo and opt_title and ":" in opt_title:
        t_lower = opt_title.lower()
        matched_mods = [m for m in HIGH_INTENT_IPO_MODIFIERS if m in t_lower]
        if len(matched_mods) < 2:
            prefix, suffix = opt_title.split(":", 1)
            prefix = prefix.strip()
            # Split only on comma or ampersand NOT surrounded by digits (prevents splitting "₹1,450" into "₹1")
            clauses = re.split(r"(?<!\d)[,&](?!\d)", suffix)
            first_clause = clauses[0].strip() if clauses else suffix.strip()

            # Guard against truncated numbers, dangling currency, or broken fragments
            if re.search(r"₹\s*[\d,]*$", first_clause) or re.search(r"[,:–—\-]$", first_clause) or len(first_clause) < 4:
                first_clause = suffix.strip()

            has_drhp = "drhp" in content_lower or "drhp" in t_lower or "sebi" in t_lower
            has_price = "price band" in content_lower or "₹" in content_lower or "per share" in content_lower
            has_dates = any(d in content_lower for d in ("dates", "open", "close", "bidding"))
            has_lot = "lot size" in content_lower or "shares" in content_lower
            has_gmp = "gmp" in content_lower or "grey market" in content_lower
            has_issue_size = "issue size" in content_lower or "crore" in content_lower or "cr" in content_lower

            new_suffix = None
            if has_drhp and has_issue_size and has_dates:
                new_suffix = f"{first_clause}, Issue Size, Dates & DRHP Details"
            elif has_price and has_dates and has_lot and has_gmp:
                new_suffix = f"{first_clause}, Price Band, Dates, Lot Size & GMP"
            elif has_price and has_dates and has_gmp:
                new_suffix = f"{first_clause}, Issue Dates, Price Band & GMP"
            elif has_price and has_dates:
                new_suffix = f"{first_clause}, Price Band & Issue Dates"

            if new_suffix:
                candidate = f"{prefix}: {new_suffix}"
                candidate = re.sub(r"\b(\w+)\s*&\s*\1\b", r"\1", candidate, flags=re.IGNORECASE)
                if len(candidate) <= 92:
                    opt_title = candidate

    # 4. Ensure Single-Company Stock / Corporate titles include high-intent equity modifiers when missing
    is_single_company_stock = (
        not is_evergreen_or_guide
        and not is_multi_entity
        and not is_single_company_ipo
        and bool(entity)
        and any(k in content_lower for k in ("share price", "q1", "q2", "q3", "q4", "results", "earnings", "quarter"))
    )
    if is_single_company_stock and opt_title and ":" in opt_title:
        t_lower = opt_title.lower()
        matched_stock_mods = [m for m in HIGH_INTENT_STOCK_MODIFIERS if m in t_lower]
        if len(matched_stock_mods) == 0:
            prefix, suffix = opt_title.split(":", 1)
            candidate = f"{prefix.strip()} Share Price & News: {suffix.strip()}"
            if len(candidate) <= 92:
                opt_title = candidate

    # Final sanity check: if the optimized title has dangling currency or ends abruptly, revert to original title
    if re.search(r"₹\s*\d+\s*,|₹\s*[\d,]*\s*$|[,:–—\-]\s*$", opt_title):
        opt_title = orig_title

    # 5. Optimize Meta Excerpt with high-ranking search terms (130-165 chars)
    if not opt_excerpt or len(opt_excerpt) < 90:
        first_p = re.search(r"<p[^>]*>(.*?)</p>", content_html or "", flags=re.DOTALL | re.IGNORECASE)
        lead = _strip_tags(first_p.group(1)) if first_p else ""
        lead = re.sub(r"^[A-Z\s/,0-9]+\s*[—\-–]\s*", "", lead).strip()
        if lead:
            opt_excerpt = lead[:158].rsplit(" ", 1)[0] + "."
    if is_single_company_ipo and opt_excerpt:
        ex_lower = opt_excerpt.lower()
        if not any(k in ex_lower for k in ("price band", "gmp", "lot size", "dates", "drhp", "rhp", "subscription")):
            tail = " Check IPO dates, price band, lot size, GMP & RHP financials."
            if len(opt_excerpt) + len(tail) <= 175:
                opt_excerpt = opt_excerpt.rstrip(".") + "." + tail

    return opt_title, opt_excerpt


def apply_neilpatel_elements(
    content_html: str,
    title: str = "",
    entity: str = "",
    category: str = "",
) -> str:
    """Applies non-destructive Neil Patel SEO & AI Visibility HTML elements:
    - Element 2: Ensures opening dateline paragraph has `class="ipo-direct-answer"`.
    - Element 1: Ensures `<div class="ipo-key-takeaways">` executive summary box is present.
    """
    if not content_html:
        return ""
    enriched = ensure_direct_answer_passage(content_html)
    enriched = ensure_key_takeaways_box(enriched, title=title, entity=entity)
    return enriched


def score_neilpatel_elements(
    title: str,
    excerpt: str,
    content_html: str,
    entity: str = "",
) -> Dict[str, Any]:
    """Computes a 100-point SEO & AI Visibility Score across all 8 Neil Patel elements."""
    elements_report: Dict[str, Dict[str, Any]] = {}
    recommendations: List[str] = []
    total_score = 0

    # Element 1: Executive Key Takeaways Box (15 pts)
    has_takeaways = "ipo-key-takeaways" in (content_html or "")
    e1_pts = 15 if has_takeaways else 0
    total_score += e1_pts
    elements_report["element_1_key_takeaways"] = {"passed": has_takeaways, "points": e1_pts, "max_points": 15}
    if not has_takeaways:
        recommendations.append("Add `<div class=\"ipo-key-takeaways\">` 3-bullet summary box after the opening paragraph.")

    # Element 2: GEO Atomic Direct-Answer Lead (15 pts)
    has_direct_class = "ipo-direct-answer" in (content_html or "")
    has_dateline = bool(re.search(r"MUMBAI|NEW DELHI|—", content_html or ""))
    e2_passed = has_direct_class and has_dateline
    e2_pts = 15 if e2_passed else (8 if has_dateline else 0)
    total_score += e2_pts
    elements_report["element_2_geo_direct_answer"] = {"passed": e2_passed, "points": e2_pts, "max_points": 15}
    if not e2_passed:
        recommendations.append("Ensure opening `<p class=\"ipo-direct-answer\">` includes a capitalized dateline and 40–75 word summary.")

    # Element 3: Original Data & Comparison Tables (15 pts)
    table_count = len(re.findall(r"<table[^>]*>", content_html or "", flags=re.IGNORECASE))
    e3_passed = table_count >= 2
    e3_pts = 15 if table_count >= 2 else (8 if table_count == 1 else 0)
    total_score += e3_pts
    elements_report["element_3_data_tables"] = {
        "passed": e3_passed,
        "table_count": table_count,
        "points": e3_pts,
        "max_points": 15,
    }
    if not e3_passed:
        recommendations.append("Include at least 2 structured HTML `<table>` elements (Key Dates Timeline + Lot Economics / Metrics).")

    # Element 4: AEO Conversational Question Headings (15 pts)
    heading_audit = audit_conversational_headings(content_html or "")
    e4_passed = heading_audit["passed"]
    e4_pts = 15 if e4_passed else (8 if len(heading_audit["question_headings"]) >= 1 else 0)
    total_score += e4_pts
    elements_report["element_4_aeo_question_headings"] = {
        "passed": e4_passed,
        "question_count": len(heading_audit["question_headings"]),
        "points": e4_pts,
        "max_points": 15,
    }
    if not e4_passed:
        recommendations.append("Include at least 3 question-phrased `<h3>` headings ending with `?` in the FAQ section.")

    # Element 5: Machine-Validated Authority & Primary Citations (15 pts)
    cit_info = extract_primary_citations(content_html or "")
    e5_passed = len(cit_info["citations"]) >= 1 and len(cit_info["mentions"]) >= 2
    e5_pts = 15 if e5_passed else (8 if len(cit_info["mentions"]) >= 1 else 0)
    total_score += e5_pts
    elements_report["element_5_authority_citations"] = {
        "passed": e5_passed,
        "citation_count": len(cit_info["citations"]),
        "mention_count": len(cit_info["mentions"]),
        "points": e5_pts,
        "max_points": 15,
    }
    if not e5_passed:
        recommendations.append("Cite at least 1 primary exchange/regulator URL (NSE/BSE/SEBI) and 2 named market sources.")

    # Element 6: Inline Financial Glossary Terms (5 pts)
    defined_terms = extract_defined_terms(content_html or "")
    e6_passed = len(defined_terms) >= 2
    e6_pts = 5 if e6_passed else (2 if len(defined_terms) == 1 else 0)
    total_score += e6_pts
    elements_report["element_6_defined_terms"] = {
        "passed": e6_passed,
        "term_count": len(defined_terms),
        "points": e6_pts,
        "max_points": 5,
    }

    # Element 7: Pillar-Spoke Topic Cluster Internal Links (10 pts)
    internal_hrefs = [
        u for u in re.findall(r'href=["\'](https://ipobulletin\.com/[^"\']+)["\']', content_html or "", flags=re.IGNORECASE)
        if "/about-us" not in u.lower()
    ]
    e7_passed = len(internal_hrefs) >= 2
    e7_pts = 10 if e7_passed else (5 if len(internal_hrefs) == 1 else 0)
    total_score += e7_pts
    elements_report["element_7_pillar_spoke_links"] = {
        "passed": e7_passed,
        "internal_link_count": len(internal_hrefs),
        "points": e7_pts,
        "max_points": 10,
    }
    if not e7_passed:
        recommendations.append("Weave at least 2 internal links to IPO Bulletin Pillar Hubs (`/ipo-calendar/`, `/open-ipos/`, `/gmp-updates/`).")

    # Element 8: CTR Title & Meta Excerpt Precision (10 pts)
    t_len = len((title or "").strip())
    ex_len = len((excerpt or "").strip())
    has_sep = ":" in (title or "") or "—" in (title or "") or "–" in (title or "")
    e8_passed = (45 <= t_len <= 95) and has_sep and (80 <= ex_len <= 200)
    e8_pts = 10 if e8_passed else (5 if (45 <= t_len <= 95) else 0)
    total_score += e8_pts
    elements_report["element_8_ctr_title_meta"] = {
        "passed": e8_passed,
        "title_length": t_len,
        "excerpt_length": ex_len,
        "points": e8_pts,
        "max_points": 10,
    }

    passed_count = sum(1 for v in elements_report.values() if v.get("passed"))
    return {
        "score": total_score,
        "max_score": 100,
        "passed_elements": passed_count,
        "total_elements": 8,
        "elements": elements_report,
        "recommendations": recommendations,
    }
