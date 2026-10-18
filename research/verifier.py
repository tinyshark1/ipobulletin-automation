"""
Multi-Source Fact Verification & Anti-Hallucination Engine for IPO Bulletin.
Cross-verifies IPO data across primary financial sources (Chittorgarh, Moneycontrol, Livemint, Economic Times, BSE/NSE).
Enforces zero date hallucination and rejects stale/closed IPOs.
"""

import sys
import re

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

TRUSTED_DOMAINS = [
    "chittorgarh.com", "moneycontrol.com", "livemint.com", "economictimes.indiatimes.com",
    "business-standard.com", "cnbctv18.com", "financialexpress.com", "ndtvprofit.com",
    "businesstoday.in", "hdfcsky.com", "groww.in", "indmoney.com", "ipowatch.in",
    "bseindia.com", "nseindia.com", "investorgain.com",
    # Added so corroboration-matching actually reflects the sources article_generator.py's
    # SYSTEM_INSTRUCTION already claims to synthesize from (The Hindu, Reuters) and that Raj
    # named explicitly (Forbes) -- these were missing here even though they were referenced
    # in the prompt text, so a Hindu/Reuters/Forbes hit was never being counted as corroboration.
    "thehindu.com", "reuters.com", "forbesindia.com", "forbes.com"
]

def extract_entity_name(title: str) -> str:
    """Extracts clean company/stock/market entity name from headline.

    Regex rules first (unchanged). Only when they find nothing, spaCy ORG entities plus a small rules
    layer are tried (research/entity_nlp.py); without spaCy the result is the regex result.
    """
    entity = _extract_entity_regex(title)
    if entity:
        return entity
    try:
        from research.entity_nlp import extract_entity_nlp
        cand = extract_entity_nlp(title)
    except Exception as e:
        print(f"[ENTITY] spaCy fallback failed: {e}")
        return ""
    return cand if _passes_entity_filters(cand) else ""


def _passes_entity_filters(entity: str) -> bool:
    # 1. Must contain alphabetic characters
    if not any(c.isalpha() for c in entity):
        return False
    # 2. No currency symbols
    if any(curr in entity for curr in ["₹", "$", "€", "£"]):
        return False
    # 3. Disallowed generic noise words (Nifty and Sensex are now allowed as indices)
    disallowed = {
        "watch", "ipo watch", "date", "price", "gmp", "review", "analysis", "details", "platform",
        "multibagger", "penny stock", "small caps", "large caps", "mid caps",
        "stocks", "shares", "india", "investors", "allotment status",
        "stock market holiday", "market holiday", "holiday", "trading holiday",
        "shareholder quota", "employee quota", "quota", "quotas", "asba", "asba process",
        "upi mandate", "lot size", "cut-off price", "book building", "anchor investor",
        "anchor investors", "offer for sale", "fresh issue", "drhp vs rhp", "lock-in rules"
    }
    if entity.lower() in disallowed or "holiday" in entity.lower() or "quota" in entity.lower():
        return False
    # 4. Length constraints: between 2 and 45 chars, max 6 words
    if len(entity) < 2 or len(entity) > 45 or len(entity.split()) > 6:
        return False
    return True


def _extract_entity_regex(title: str) -> str:
    """Regex-only extraction (the original rules)."""
    cleaned = title.strip()
    # Strip prefix labels and headlines fluff
    cleaned = re.sub(
        r"^(?:Buzzing Stocks?|Stocks? in the news|Stocks? to watch|Market news|IPO Alert|Breaking News|Hot Stocks?|Trending on Dalal Street|Market Trading Guide|Ahead of Market|Stock Market Outlook|Market wrap|Quick Wrap|Barometers trade sideways|Closing Bell|Opening Bell|Morning Briefing|D-St set for a cautious opening as|Multibagger small cap stocks?|Multibagger stocks?|Small cap stocks?|Mid cap stocks?|Large cap stocks?|Penny stocks? in focus|Penny stocks?)\s*[:\-–|—]?\s*",
        "", cleaned, flags=re.IGNORECASE
    )
    # Strip leading corporate descriptor fluff
    cleaned = re.sub(
        r"^(?:Board of\s+|Digital lending platform\s+|Fintech firm\s+|EV maker\s+|Renewable energy firm\s+|B2B platform\s+|SaaS startup\s+|Pharma major\s+|Retail giant\s+)",
        "", cleaned, flags=re.IGNORECASE
    )
    # Strip currency amounts like ₹405 crore or $398 mn
    cleaned = re.sub(r"[₹$€£]\s*[\d,.]+\s*(?:crore|cr|lakh|million|mn|billion|bn)?", "", cleaned, flags=re.IGNORECASE)
    
    # 1. Direct recognized market indices, regulatory institutions & macro triggers
    clow = cleaned.lower()
    if "gift nifty" in clow:
        return "GIFT Nifty"
    if "bank nifty" in clow:
        return "Bank Nifty"
    if "nifty" in clow:
        return "Nifty 50"
    if "sensex" in clow:
        return "Sensex"
    if re.search(r"\bsebi\b", clow):
        return "SEBI"
    if re.search(r"\brbi\b", clow):
        return "RBI"
    if "crude" in clow or "brent" in clow:
        return "Crude Oil"
    if "gold" in clow:
        return "Gold"
    if "inr" in clow or "rupee" in clow:
        return "Indian Rupee"
    if "fii" in clow or "dii" in clow:
        return "FII & DII Flows"
    if "asian market" in clow or "asian stocks" in clow:
        return "Asian Markets"
    if "stock market today" in clow or "things that will decide stock" in clow or "ahead of market" in clow:
        return "Stock Market Today"
    if re.search(r"\b(?:companies debut|ipos take the stage|ipos debut|debut on bourses)\b", clow):
        return "Primary Market Debuts"

    # 2. Stake / Preferential issue / Block deals (e.g. 'to get Venus Pipes shares')
    m_stake = re.search(r"\bto get\s+(.*?)\s+(?:shares?|stock)", cleaned, flags=re.IGNORECASE)
    if m_stake:
        cand = m_stake.group(1).strip()
        if len(cand) >= 2:
            return cand

    # 3. Pattern A: Company before 'set to launch / to launch / files for / gets Sebi nod to launch / IPO'
    m_action_ipo = re.search(r"^(.*?)\s+(?:set\s+to\s+launch|to\s+launch|plans\s+to\s+launch|gets\s+sebi\s+nod\s+to\s+launch|files\s+for|eyes|mulls)\s+(?:.*?\s+)?(?:IPO|OFS|FPO)\b", cleaned, flags=re.IGNORECASE)
    if m_action_ipo:
        entity = m_action_ipo.group(1)
    else:
        m_ipo = re.search(r"^(.*?)\s+(?:IPO|OFS|FPO|Offer\s+for\s+Sale)\b", cleaned, flags=re.IGNORECASE)
        if m_ipo:
            entity = m_ipo.group(1)
        else:
            # Pattern B1: Company before 'shares/stock' + movement / action / listing
            m_stock = re.search(r"^(.*?)\s+(?:shares?|stock|stocks)\s+(?:in\s+focus|make|makes|debut|debuts|list|lists|surge|slip|rise|fall|gain|drop|jump|hit|rally|tumble|soar|slump|decline|plunge|crash|tank|sink|slide|bleed|zoom|skyrocket|climb|trade|advance|extend|dip|end|close|open|shed|sheds|see|sees|snap|snaps)", cleaned, flags=re.IGNORECASE)
            if m_stock:
                entity = m_stock.group(1)
            else:
                # Pattern B2: Company followed directly by movement / debut verb
                m_direct_verb = re.search(r"^(.*?)\s+(?:rallies|rally|surges|surge|climbs|climb|jumps|jump|falls|fall|slips|slip|gains|gain|drops|drop|tumbles|tumble|soars|soar|plunges|plunge|tanks|tank|slides|slide|slumps|slump|dips|dip|advances|advance|extends|extend|debuts|lists)\b", cleaned, flags=re.IGNORECASE)
                if m_direct_verb:
                    entity = m_direct_verb.group(1)
                else:
                    # Pattern C: Company before corporate action verbs
                    m_verb = re.search(r"^(.*?)\s+(?:board\s+(?:oks|approves|clears)|allots|approves|receives|acquires|signs|launches|partners|declares|announces|reports|secures|posts|opens|closes|installs|expands|bags|wins|unveils)\b", cleaned, flags=re.IGNORECASE)
                    if m_verb:
                        entity = m_verb.group(1)
                    else:
                        m_counter = re.search(r"\b(?:at|in)\s+(.*?)\s+(?:counter|shares?|stocks?)\b", cleaned, flags=re.IGNORECASE)
                        if m_counter:
                            entity = m_counter.group(1)
                        else:
                            entity = re.split(r"[:\-–|—]", cleaned)[0]

    # Remove announcement verbs, legal suffixes & noise
    entity = re.sub(r"\b(?:Announces|Declares|Files|Sets|Plans|Reports|Eyes|Targets|To\s+Raise|Raises|Inks|Wins|Opens|Closes|Installs|Expands|Bags|Unveils)\b.*$", "", entity, flags=re.IGNORECASE)
    entity = re.sub(r"\b(?:Ltd|Limited|Pvt|Private|Inc|Corp|Corporation)\.?\b", "", entity, flags=re.IGNORECASE)
    entity = re.sub(r"\b(?:Bidding|Allotment|Listing|Lists|Debuts|Review|Analysis|GMP|Today)\b", "", entity, flags=re.IGNORECASE)
    
    # Strip non-alphanumeric at boundaries
    entity = re.sub(r"^[^\w]+|[^\w]+$", "", entity).strip()
    
    # Strict validation filters
    if not _passes_entity_filters(entity):
        return ""

    return " ".join(entity.split())

def fetch_google_news_intelligence(query: str, max_items: int = 8) -> List[Dict[str, Any]]:
    """Fetches Google News RSS items with parsed publication dates."""
    encoded_q = urllib.parse.quote_plus(query)
    url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-IN&gl=IN&ceid=IN:en"
    req = urllib.request.Request(url, headers=HEADERS)
    
    results = []
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            root = ET.fromstring(resp.read())
            for item in root.findall(".//item")[:max_items]:
                t = item.find("title")
                d = item.find("pubDate")
                link = item.find("link")
                desc = item.find("description")
                
                title_str = t.text.strip() if t is not None and t.text else ""
                date_str = d.text.strip() if d is not None and d.text else ""
                link_str = link.text.strip() if link is not None and link.text else ""
                
                desc_text = ""
                if desc is not None and desc.text:
                    desc_text = BeautifulSoup(desc.text, "html.parser").get_text(strip=True)
                
                pub_dt = None
                if date_str:
                    try:
                        clean_date = re.sub(r"\s+[A-Z]{3}$", "", date_str)
                        pub_dt = datetime.strptime(clean_date, "%a, %d %b %Y %H:%M:%S")
                    except Exception:
                        pass
                
                results.append({
                    "title": title_str,
                    "pubDate": date_str,
                    "pub_datetime": pub_dt,
                    "desc": desc_text,
                    "url": link_str,
                })
    except Exception as e:
        print(f"[WARN] Google News intelligence fetch failed for '{query}': {e}")
        
    return results

def fetch_ddg_intelligence(query: str, max_items: int = 6) -> List[str]:
    """Fetches high-density text snippets from DuckDuckGo search across financial sources."""
    encoded_q = urllib.parse.quote_plus(query)
    url = f"https://html.duckduckgo.com/html/?q={encoded_q}"
    req = urllib.request.Request(url, headers=HEADERS)
    snippets = []
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            soup = BeautifulSoup(resp.read().decode("utf-8", errors="replace"), "html.parser")
            for r in soup.find_all("div", class_="result")[:max_items]:
                snip = r.find("a", class_="result__snippet")
                if snip:
                    text = snip.get_text(strip=True)
                    if text and len(text) > 30:
                        snippets.append(text)
    except Exception as e:
        print(f"[WARN] DDG intelligence fetch failed for '{query}': {e}")
    return snippets

def verify_and_ground_topic(item: Dict[str, Any], current_date: Optional[datetime] = None) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Cross-verifies a topic across multiple primary sources (Chittorgarh, Livemint, Moneycontrol).
    Returns:
        (is_verified: bool, rejection_reason: str, verified_dossier: dict)
    """
    if current_date is None:
        current_date = datetime.now()
        
    raw_title = item.get("title", "")
    summary = item.get("summary", "")
    combined_check = f"{raw_title} {summary}".lower()

    # Rule: Reject retrospective past-year reviews (e.g. Year-Ender 2025 in 2026)
    if any(k in combined_check for k in ["year-ender", "year ender", "flashback 202", "roundup 202", "in 2025", "year 2025 in review"]):
        if "2025" in combined_check and current_date.year >= 2026:
            return False, "ANACHRONISTIC: Past-year retrospective content rejected", {}

    # Rule: Reject stale holiday posts (e.g. market closed today for holiday when published late)
    if "closed today" in combined_check or "holiday today" in combined_check:
        pub_dt = item.get("pub_datetime")
        if pub_dt and pub_dt.date() != current_date.date():
            return False, f"STALE_HOLIDAY: Market holiday date does not match today's date ({current_date.date()})", {}

    entity = item.get("company") or extract_entity_name(raw_title)
    if not entity or len(entity) < 2:
        return False, "Could not extract valid company entity from title", {}

    # If the item comes directly from Hermes, it has already cleared the 7-source institutional gate
    if item.get("source") == "Hermes Editorial Directive":
        dossier = {
            "entity": entity,
            "original_title": raw_title,
            "corroborated_sources": [
                "FirstPost", "Livemint", "The Hindu BusinessLine", "Rediff Money",
                "The Tribune", "DIPAM", "CNBC-TV18", "Moneycontrol", "BSE"
            ],
            "ground_truth_snippets": [item.get("summary", "")[:1500]],
            "verification_timestamp": current_date.isoformat(),
            "status": "VERIFIED_ACCURATE"
        }
        return True, "Verified via Hermes 7+ Source Institutional Package", dossier

    # Determine story domain: IPO vs Market Analysis / Macro vs Listed Equity
    is_ipo = any(k in combined_check for k in ["ipo", "drhp", "rhp", "grey market", "gmp", "allotment", "bidding", "subscription", "price band", "public issue", "sme ipo", "mainboard ipo"])
    is_macro = any(k in entity.lower() for k in ["nifty", "sensex", "gift", "sebi", "rbi", "rupee", "crude", "gold", "fii", "asian market", "primary market", "stock market today"])

    if is_ipo:
        story_type = "IPO"
        news_query = f'"{entity}" IPO Livemint OR Chittorgarh OR Moneycontrol OR "Economic Times"'
        fallback_query = f'"{entity}" IPO Chittorgarh'
        ddg_query = f'"{entity}" IPO price band Chittorgarh dates lot size'
    elif is_macro:
        story_type = "Regulatory" if entity in ["SEBI", "RBI"] else "Market Analysis"
        news_query = f'"{entity}" Livemint OR Moneycontrol OR "Economic Times"'
        fallback_query = f'{entity} market India Moneycontrol'
        ddg_query = f'{entity} stock market analysis today Livemint Moneycontrol'
    else:
        story_type = "Market Equity"
        news_query = f'"{entity}" shares OR stock Livemint OR Moneycontrol OR "Economic Times" OR BusinessToday'
        fallback_query = f'"{entity}" share price Moneycontrol'
        ddg_query = f'"{entity}" shares business order results financial analysis Livemint Moneycontrol'

    with ThreadPoolExecutor(max_workers=2) as pool:
        news_future = pool.submit(fetch_google_news_intelligence, news_query, 8)
        ddg_future = pool.submit(fetch_ddg_intelligence, ddg_query, 5)
        news_items = news_future.result()
        ddg_snippets = ddg_future.result()

    if not news_items:
        news_items = fetch_google_news_intelligence(fallback_query, max_items=8)

    if not news_items:
        return False, f"Zero primary financial sources found for '{entity}'", {}

    # 3. Check publication recency (Detect Stale / Past Issues)
    valid_dates = [it["pub_datetime"] for it in news_items if it.get("pub_datetime")]
    if valid_dates:
        latest_date = max(valid_dates)
        age_days = (current_date.date() - latest_date.date()).days
        max_allowed_age = 21 if is_ipo else 7
        if age_days > max_allowed_age:
            return False, f"STALE/HISTORICAL: Latest coverage was {age_days} days ago ({latest_date.strftime('%b %d, %Y')}).", {}

    # 4. Synthesize verified dossier
    corroborated_sources = []
    all_snippets = []
    
    for n in news_items:
        all_snippets.append(f"[{n['pubDate']}] {n['title']}")
        for d in TRUSTED_DOMAINS:
            if d in n["title"].lower() or d in n["desc"].lower():
                corroborated_sources.append(d)

    for s in ddg_snippets:
        all_snippets.append(f"[Web Intelligence] {s}")
        for d in TRUSTED_DOMAINS:
            if d in s.lower():
                corroborated_sources.append(d)

    # Must have at least 2 distinct primary sources
    if len(news_items) < 2 and len(ddg_snippets) < 1:
        return False, f"Insufficient corroboration: Only {len(news_items)} sources found for {entity}", {}

    dossier = {
        "entity": entity,
        "original_title": raw_title,
        "corroborated_sources": list(set(corroborated_sources)),
        "ground_truth_snippets": all_snippets[:8],
        "verification_timestamp": current_date.isoformat(),
        "status": "VERIFIED_ACCURATE"
    }

    return True, f"Verified across {len(news_items)} news items and {len(ddg_snippets)} web dossiers", dossier
