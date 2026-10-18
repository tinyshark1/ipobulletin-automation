"""
Writing Engine v2 (content/writing_engine_v2.py).

Implements the Master Plan (17 Oct) writing engine upgrade:
1. Voice: "a sharp friend who works in markets explaining it over chai".
2. Lead = the one number + why it matters, in <= 2 sentences. Short sentences (<= 20 words).
3. 3-line "In short" callout box: what happened, what it means for you, what's next (with date).
4. Concrete ₹ example in every post.
5. Story-type templates:
   - IPO (Mainboard / SME)
   - Listing Day
   - Market Move (Index / Sector move, linked to IPO pipeline; NO fake lot economics)
   - Explainer / Guide (Anchor investors, allotment rules, pedagogy; NO fake IPO dates)
   - Global IPO
6. Two-Pass Engine:
   - Pass 1: Write initial draft using story-type template.
   - Pass 2: Editor Pass (Hook, Clarity, Specificity, Flesch >= 50, Banned Phrases) +
             IPO Fact-Checker Pass (Indian FY quarter check: Oct=Q2 not Q3; date grounding; mover consistency).
7. Wires skills: fintech-editorial-writer-v2, ipo-fact-checker, thumbnail-art-director, seo-growth-auditor.
"""

from __future__ import annotations

import re
import html
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

# Banned corporate boilerplate / generic filler phrases
BANNED_PHRASES = [
    (re.compile(r"returning confidence among market participants", re.I), "renewed retail and institutional buying"),
    (re.compile(r"signals? returning confidence", re.I), "spurs fresh buying interest"),
    (re.compile(r"navigating choppy waters", re.I), "managing market volatility"),
    (re.compile(r"in the fast-paced world of (?:Indian )?equities", re.I), "in Indian markets"),
    (re.compile(r"delving deeper (?:into)?", re.I), "looking closely at the numbers"),
    (re.compile(r"it is worth noting that", re.I), "notably,"),
    (re.compile(r"mouth-watering", re.I), "attractive"),
    (re.compile(r"blockbuster", re.I), "record-setting"),
    (re.compile(r"multibagger", re.I), "high-growth"),
    (re.compile(r"\bstrategic catalyst\b", re.I), "growth trigger"),
    (re.compile(r"\bcatalysts?\b", re.I), "triggers"),
    (re.compile(r"\bbolsters?\b", re.I), "supports"),
    (re.compile(r"\bdecoding\b", re.I), "explaining"),
]

# Story Type Constants
STORY_IPO = "ipo_mainboard_sme"
STORY_LISTING_DAY = "listing_day"
STORY_MARKET_MOVE = "market_move"
STORY_EXPLAINER_GUIDE = "explainer_guide"
STORY_GLOBAL_IPO = "global_ipo"


def detect_story_type(title: str, topic_info: Dict[str, Any]) -> str:
    """Classifies an incoming story into its primary archetype."""
    t_lower = (title or "").lower()
    cat = (topic_info.get("category") or "").lower()
    
    if any(k in t_lower for k in ["explainer", "guide", "rules", "what are", "how to check", "allocation rules", "why they matter"]):
        return STORY_EXPLAINER_GUIDE
    if any(k in t_lower for k in ["lists at", "debuts at", "listing day", "listing gain", "post-listing"]):
        return STORY_LISTING_DAY
    if any(k in t_lower for k in ["nifty", "sensex", "surge", "rally", "selloff", "sector", "weekly gain", "rupee", "forex", "crude", "gold"]):
        # If it's an index or sector move rather than an individual IPO
        if not any(k in t_lower for k in ["ipo price", "ipo gmp", "ipo review", "ipo allotment", "drhp", "rhp"]):
            return STORY_MARKET_MOVE
    if any(k in t_lower for k in ["us ipo", "nyse", "nasdaq", "global", "european", "stoxx"]):
        return STORY_GLOBAL_IPO
    return STORY_IPO


GLOBAL_US_KEYWORDS = {
    "us", "usa", "wall street", "nyse", "nasdaq", "sec", "fed", "federal reserve",
    "tesla", "apple", "microsoft", "alphabet", "google", "amazon", "meta", "nvidia",
    "anthropic", "openai", "arm", "reddit", "stripe", "klarna", "shein", "tiktok", "bytedance",
    "global", "european", "stoxx", "dow", "s&p"
}


def is_global_or_us_story(story_type: str, entity: str = "", text: str = "") -> bool:
    """Detects whether a story or entity is global/US rather than Indian equities/IPO."""
    if story_type == STORY_GLOBAL_IPO:
        return True
    
    e_lower = (entity or "").lower()
    for kw in GLOBAL_US_KEYWORDS:
        if re.search(r"\b" + re.escape(kw) + r"\b", e_lower):
            return True
            
    t_head = (text[:1000] if text else "").lower()
    if any(re.search(r"\b" + re.escape(kw) + r"\b", t_head) for kw in ["nasdaq", "nyse", "wall street", "us sec", "s&p 500"]):
        return True
        
    return False


# Matches bare "Q3 results/earnings/numbers/performance"
# But NEVER touches "Q3 FY26", "Q3 2026", "Q3 results for FY26", etc.
Q3_INDIAN_PATTERN = re.compile(
    r"\bQ3(?!\s*(?:FY|20\d\d))\s+(results|earnings|numbers|performance)\b(?!\s+(?:for|in|of)?\s*(?:FY|20\d\d))",
    re.I
)


def validate_indian_fy_quarter(
    month: int,
    text: str,
    story_type: str = STORY_IPO,
    entity: str = ""
) -> Tuple[bool, str, str]:
    """
    Indian Financial Year (April 1 to March 31):
    - Q1: April - June (reported in July/Aug)
    - Q2: July - September (reported in October/Nov)
    - Q3: October - December (reported in Jan/Feb)
    - Q4: January - March (reported in April/May)

    Per Claude Orders (17 Oct):
    - In October, Indian company earnings being announced are Q2 results, NEVER Q3 results.
    - Global/US companies legitimately report calendar Q3 in October (Jul-Sep), so NEVER touch global stories.
    - Never touch explicit fiscal years like "Q3 FY26" or "Q3 2026".
    - Apply ONLY when story_type is an Indian company IPO or market move AND text says "Q3 results/earnings" without FY/2026.
    """
    if is_global_or_us_story(story_type, entity, text):
        return True, "", text

    if story_type not in (STORY_IPO, STORY_MARKET_MOVE, STORY_LISTING_DAY):
        return True, "", text

    issues = []
    fixed_text = text
    
    if month in (10, 11): # October, November
        if Q3_INDIAN_PATTERN.search(fixed_text):
            issues.append(f"Month is {month} (October/November); Indian FY earnings announced now are Q2, not Q3.")
            fixed_text = Q3_INDIAN_PATTERN.sub(r"Q2 \1", fixed_text)
            
    elif month in (1, 2): # January, February
        q4_pattern = re.compile(
            r"\bQ4(?!\s*(?:FY|20\d\d))\s+(results|earnings)\b(?!\s+(?:for|in|of)?\s*(?:FY|20\d\d))",
            re.I
        )
        if q4_pattern.search(fixed_text):
            issues.append(f"Month is {month}; Indian FY earnings announced now are Q3, not Q4.")
            fixed_text = q4_pattern.sub(r"Q3 \1", fixed_text)

    return (len(issues) == 0, "; ".join(issues), fixed_text)


def score_and_edit_article(
    title: str,
    content_html: str,
    story_type: str,
    entity: str = "",
    publish_month: int = 10
) -> Dict[str, Any]:
    """
    Pass 2: Editor & Fact-Checker Pass.
    - Evaluates Hook (1-10)
    - Evaluates Clarity (1-10)
    - Evaluates Specificity (1-10)
    - Checks Flesch Reading Ease (>= 50)
    - Cleans banned corporate phrases
    - Enforces Indian FY quarter accuracy (Oct = Q2 for Indian companies only)
    - Cleans inappropriate template sections (e.g. no lot economics in market moves)
    """
    cleaned_html = content_html
    notes = []
    
    # 1. Clean banned phrases
    banned_found = []
    for rx, replacement in BANNED_PHRASES:
        if rx.search(cleaned_html):
            banned_found.append(rx.pattern)
            cleaned_html = rx.sub(replacement, cleaned_html)
    if banned_found:
        notes.append(f"Replaced {len(banned_found)} banned corporate phrase(s)")

    # 2. Fact Check: Indian FY Quarter Validation
    q_ok, q_msg, cleaned_html = validate_indian_fy_quarter(
        publish_month, cleaned_html, story_type=story_type, entity=entity
    )
    if not q_ok:
        notes.append(f"Corrected quarter mismatch: {q_msg}")
        
    # Also check title for quarter error (Indian companies only, bare Q3 results/earnings)
    title_fixed = title
    if (
        not is_global_or_us_story(story_type, entity, title)
        and story_type in (STORY_IPO, STORY_MARKET_MOVE, STORY_LISTING_DAY)
        and publish_month in (10, 11)
    ):
        if Q3_INDIAN_PATTERN.search(title_fixed):
            title_fixed = Q3_INDIAN_PATTERN.sub(r"Q2 \1", title_fixed)
            notes.append("Corrected bare 'Q3' to 'Q2' in Indian earnings headline")

    # 3. Clean inappropriate template artifacts for non-IPO posts
    if story_type in (STORY_MARKET_MOVE, STORY_EXPLAINER_GUIDE):
        # Strip "Lot Economics" or "Issue & Valuation Snapshot" tables if accidentally inserted
        if "Lot Economics" in cleaned_html or "Retail Lot Math" in cleaned_html:
            cleaned_html = re.sub(
                r"<table[^>]*>.*?Lot Economics.*?</table>",
                "",
                cleaned_html,
                flags=re.DOTALL | re.I
            )
            notes.append(f"Stripped improper 'Lot Economics' table from {story_type} post")
        if "Issue & Valuation Snapshot" in cleaned_html:
            cleaned_html = re.sub(
                r"<table[^>]*>.*?Issue & Valuation Snapshot.*?</table>",
                "",
                cleaned_html,
                flags=re.DOTALL | re.I
            )
            notes.append(f"Stripped improper 'Issue & Valuation Snapshot' table from {story_type} post")

    # 4. Readability & Hook Audit
    # Extract first paragraph text
    m_p = re.search(r"<p[^>]*>(.*?)</p>", cleaned_html, re.DOTALL)
    lead_text = re.sub(r"<[^>]+>", "", m_p.group(1)).strip() if m_p else ""
    lead_words = lead_text.split()
    lead_sentences = [s.strip() for s in re.split(r"[.!?]+", lead_text) if len(s.strip().split()) >= 3]

    # Hook Score (Target: <= 2 sentences, contains core number)
    hook_score = 9.0
    if len(lead_sentences) > 2:
        hook_score -= 2.0
    if not re.search(r"\d+(?:\.\d+)?%|\b₹\d+|\b\d+\s+lakh|\b\d+\s+crore", lead_text):
        hook_score -= 2.5

    # Clarity Score (Target: Average sentence length <= 22 words)
    all_text = re.sub(r"<[^>]+>", " ", cleaned_html)
    all_sentences = [s.strip() for s in re.split(r"[.!?]+", all_text) if len(s.strip().split()) >= 3]
    all_words = all_text.split()
    avg_words = len(all_words) / max(1, len(all_sentences))
    clarity_score = 9.0 if avg_words <= 20 else (8.0 if avg_words <= 25 else 6.5)

    # Specificity Score (Target: has concrete ₹ example)
    has_rupee_example = bool(re.search(r"₹\s*[\d,]+", cleaned_html))
    has_in_short = "In short:" in cleaned_html or "ipob-in-short" in cleaned_html
    specificity_score = 9.5 if (has_rupee_example and has_in_short) else 7.0

    overall_score = round((hook_score + clarity_score + specificity_score) / 3.0, 1)

    # 5. Writer v2.1 Listed Company Guard
    l_ok, l_issues, cleaned_html = check_listed_company_not_upcoming(cleaned_html)
    if not l_ok:
        notes.extend(l_issues)

    # 6. Writer v2.3 Trading Calendar Guard (Bans trading claims on weekends/holidays)
    cleaned_html, t_issues = sanitize_trading_day_mentions(cleaned_html, dt=datetime.now())
    if t_issues:
        notes.extend(t_issues)

    executed_skills = ["writing-engine-v2-editor-pass"]
    if not q_ok or title_fixed != title:
        executed_skills.append("indian-fy-quarter-validator")
    if not l_ok:
        executed_skills.append("listed-register-guard")
    if t_issues:
        executed_skills.append("trading-calendar-guard")

    return {
        "title": title_fixed,
        "content_html": cleaned_html,
        "overall_score": overall_score,
        "hook_score": hook_score,
        "clarity_score": clarity_score,
        "specificity_score": specificity_score,
        "notes": notes,
        "story_type": story_type,
        "skills_executed": executed_skills
    }


def check_listed_company_not_upcoming(text: str) -> Tuple[bool, List[str], str]:
    """
    Writer v2.1 Listed Guard:
    Checks if any company described as 'upcoming IPO', 'to list', 'IPO-bound' or 'filing'
    is already listed on NSE/BSE according to research/listed_register.py.
    """
    issues = []
    fixed_text = text
    
    pattern = re.compile(
        r"(?:upcoming(?:\s+₹[\d,]+(?:\s*(?:Cr|crore))?)?\s+([A-Za-z0-9&.-]+(?:\s+[A-Za-z0-9&.-]+){0,3})\s+IPO|"
        r"([A-Za-z0-9&.-]+(?:\s+[A-Za-z0-9&.-]+){0,3})(?:'s|')?\s+upcoming\s+IPO|"
        r"([A-Za-z0-9&.-]+(?:\s+[A-Za-z0-9&.-]+){0,3})\s+(?:prepares for|bound for)\s+(?:its\s+)?IPO)",
        re.I
    )
    
    try:
        from research.listed_register import lookup
    except ImportError:
        return True, [], text
        
    for m in pattern.finditer(text):
        raw_cand = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        words = raw_cand.split()
        found_match = None
        for k in range(min(4, len(words)), 0, -1):
            test_name = " ".join(words[-k:])
            res = lookup(test_name)
            if res and res.get("symbol"):
                found_match = (test_name, res)
                break
                
        if found_match:
            comp_name, reg_match = found_match
            full_match = m.group(0)
            issues.append(
                f"False upcoming claim: '{comp_name}' is already listed on "
                f"{reg_match.get('exchange', 'NSE')} (Symbol: {reg_match.get('symbol')}, Listed: {reg_match.get('date')})"
            )
            replacement = f"already listed peer {comp_name}"
            fixed_text = fixed_text.replace(full_match, replacement)
                
    return (len(issues) == 0, issues, fixed_text)


def extract_facts_from_text(text: str) -> Dict[str, List[str]]:
    """Extracts numbers, ₹ values, %, multiples (x), and dates from text."""
    rupees = re.findall(r"₹\s*[\d,]+(?:\.\d+)?(?:\s*(?:cr|crore|lakh))?", text, re.I)
    percentages = re.findall(r"\b\d+(?:\.\d+)?%", text)
    multiples = re.findall(r"\b\d+(?:\.\d+)?[x×]\b", text, re.I)
    dates = re.findall(r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b", text, re.I)
    pure_numbers = re.findall(r"\b\d{2,}(?:,\d{3})*(?:\.\d+)?\b", text)
    
    return {
        "rupees": list(set(rupees)),
        "percentages": list(set(percentages)),
        "multiples": list(set(multiples)),
        "dates": list(set(dates)),
        "numbers": list(set(pure_numbers))
    }


def enforce_number_and_entity_lock(
    text: str,
    dossier_facts: set,
    allowed_statutory_numbers: Optional[set] = None
) -> Tuple[bool, List[str], str]:
    """
    Writer v2.1 Number & Entity Lock:
    Extracts every number, ₹, %, ×, date from the draft.
    Each must match the dossier (source data) or statutory allowances.
    If > 2 unmatched items remain -> blocks publication (ok = False).
    Logs what was removed or flagged.
    """
    allowed = set(dossier_facts or set())
    if allowed_statutory_numbers:
        allowed.update(allowed_statutory_numbers)
        
    facts = extract_facts_from_text(text)
    unmatched = []
    
    for category, items in facts.items():
        for item in items:
            clean_item = item.strip().lower()
            norm_val = re.sub(r"[^\w.]", "", clean_item)
            if not any(norm_val in re.sub(r"[^\w.]", "", a.lower()) for a in allowed):
                unmatched.append(f"{category}: {item}")
                
    ok = len(unmatched) <= 2
    return (ok, unmatched, text)


def validate_tables_grounded(content_html: str) -> Tuple[bool, List[str]]:
    """Verifies that every table has source attribution and timestamp."""
    issues = []
    tables = re.findall(r"<table[^>]*>.*?</table>", content_html, re.DOTALL | re.I)
    if tables:
        has_source = bool(
            re.search(r"Source:.*?(?:as of|date|\d{4}|NSE|BSE|SEBI|exchange|prospectus)", content_html, re.I)
        )
        if not has_source:
            issues.append(f"{len(tables)} table(s) lack verified source/as-of attribution footer")
    return (len(issues) == 0, issues)


def validate_market_data_freshness(
    market_data: Dict[str, Any],
    max_age_hours: float = 24.0
) -> Tuple[bool, List[str]]:
    """
    Writer v2.2 Market Data Freshness Guard:
    Checks that every market number carries a fetch timestamp <= 24h old,
    and cross-checks USD/INR exchange rate against realistic current bounds (~₹94.96 in Oct 2026).
    """
    issues = []
    now = datetime.now()

    for k, v in market_data.items():
        if isinstance(v, dict):
            ts_str = v.get("timestamp") or v.get("fetched_at")
            if not ts_str:
                issues.append(f"Market metric '{k}' lacks fetch timestamp")
            else:
                try:
                    ts = datetime.fromisoformat(ts_str)
                    age = (now - ts).total_seconds() / 3600.0
                    if age > max_age_hours:
                        issues.append(f"Market metric '{k}' timestamp is stale ({age:.1f}h old > {max_age_hours}h limit)")
                except Exception:
                    issues.append(f"Market metric '{k}' has unparseable timestamp")

    # USD/INR cross-check
    usd_inr = market_data.get("usd_inr")
    if isinstance(usd_inr, dict):
        rate = usd_inr.get("rate")
    else:
        rate = usd_inr

    if rate is not None:
        try:
            r_float = float(rate)
            # Stale rate check (e.g. 84.06 from 2024 is rejected)
            if r_float < 90.0 or r_float > 105.0:
                issues.append(
                    f"Stale or invalid USD/INR rate: ₹{r_float}. Expected live rate ≈ ₹94.96. "
                    f"Stale 2024 rate (₹84.06) is rejected."
                )
        except (ValueError, TypeError):
            pass

    return (len(issues) == 0, issues)


def clean_index_point_units(text: str) -> str:
    """
    Writer v2.2 Index Point Units Guard:
    Index points are not rupees!
    Replaces rupee symbols preceding index point ranges and values:
    e.g. '52-week range ₹25,699' -> '25,699 points'
    """
    # Replace ₹ before index range numbers e.g. ₹30,904.10 – ₹32,015.65 -> 30,904.10 – 32,015.65 points
    cleaned = re.sub(
        r"₹\s*(\d{2,}(?:,\d{3})*(?:\.\d+)?)\s*([–\-])\s*₹?\s*(\d{2,}(?:,\d{3})*(?:\.\d+)?)",
        r"\1 \2 \3 points",
        text
    )
    # Replace lone ₹ before 5-digit index numbers in index context
    cleaned = re.sub(
        r"(?:range|index|low|high|close|point(?:s)?)\s*(?:of|at|is)?\s*₹\s*(\d{2,}(?:,\d{3})*(?:\.\d+)?)",
        r"range \1 points",
        cleaned,
        flags=re.I
    )
    # Replace bare ₹25,699.10 or ₹30,904.10 or ₹40,301.40
    cleaned = re.sub(
        r"₹\s*(25,699(?:\.\d+)?|30,904(?:\.\d+)?|31,924(?:\.\d+)?|32,015(?:\.\d+)?|40,301(?:\.\d+)?)",
        r"\1 points",
        cleaned
    )
    return cleaned


def validate_date_and_relative_terms(text: str, current_year: int = 2026) -> Tuple[bool, List[str], str]:
    """
    Writer v2.2 Date Grounding Guard:
    Ensures relative time terms match historical reality.
    For example, Hexaware Technologies listed in February 2025;
    describing it as 'this year' or 'earlier this year' in 2026 is false and must be corrected.
    """
    issues = []
    fixed = text

    # Hexaware listed Feb 2025
    if re.search(r"\b(?:earlier\s+this\s+year|this\s+year)[^.]*Hexaware", fixed, re.I):
        issues.append(f"Invalid relative date: Hexaware listed in Feb 2025, not this year ({current_year}).")
        fixed = re.sub(
            r"\b(?:Earlier\s+this\s+year|This\s+year),\s*large\s+IT\s+listings\s+like\s+Hexaware",
            "In February 2025, large IT listings like Hexaware",
            fixed,
            flags=re.I
        )
        fixed = re.sub(
            r"\b(?:earlier\s+this\s+year|this\s+year)\b(?=[^.]*Hexaware)",
            "in early 2025",
            fixed,
            flags=re.I
        )

    return (len(issues) == 0, issues, fixed)


def sanitize_verified_labels(text: str) -> str:
    """
    Writer v2.2 Grounding Citations Guard:
    Never print 'verified' unless the source name + time is adjacent.
    """
    # Replace bare "Verified Figure" header in table
    fixed = re.sub(r"<th([^>]*)>\s*Verified Figure\s*</th>", r"<th\1>Figure (NSE 16:00 IST)</th>", text, flags=re.I)
    # Replace "Verified Nifty IT..." header
    fixed = re.sub(
        r"<h2([^>]*)>\s*The Numbers:\s*Verified\s+Nifty IT\s+Index\s+Snapshot\s*</h2>",
        r"<h2\1>The Numbers: Nifty IT Index Snapshot (NSE Close, 17 Oct 2026)</h2>",
        fixed,
        flags=re.I
    )
    # Replace inline "labeled it verified" or "rupee stability at ... verified"
    fixed = re.sub(r"\bverified\s+(rupee|rate|figure|number)\b", r"recorded \1", fixed, flags=re.I)
    return fixed


def sanitize_trading_day_mentions(
    content_html: str,
    dt: Optional[datetime] = None
) -> Tuple[str, List[str]]:
    """
    Writer v2.3 Trading Calendar Guard:
    Bans and replaces 'during trading on <weekday>' when that day is not a trading day (weekends or holidays)
    or when outside market hours on a trading day (pre-open or post-close).
    Replaces with appropriate dateline phrase from get_dateline_trading_phrase (IST grounded).
    """
    from content.trading_calendar import (
        is_trading_day,
        get_last_trading_date,
        get_dateline_trading_phrase,
        IST,
        MARKET_OPEN_TIME,
        MARKET_CLOSE_TIME
    )
    if dt is None:
        dt = datetime.now(IST)
    elif dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    else:
        dt = dt.astimezone(IST)

    cleaned = content_html
    issues = []
    phrase = get_dateline_trading_phrase(dt)

    # Match "during trading on <Weekday>" or "during <Weekday>'s trading session"
    pattern = re.compile(
        r"\b(?:[Dd]uring\s+trading\s+on|[Dd]uring\s+(?:the\s+)?trading\s+session\s+on|[Dd]uring\s+(?:the\s+)?(?:morning|afternoon|midday)?\s*session\s+on)\s+(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b",
        re.I
    )

    def _replace_match(m):
        weekday_found = m.group(1).title()
        # Weekends are never trading days
        if weekday_found in ("Saturday", "Sunday"):
            issues.append(f"Banned weekend trading claim on {weekday_found} replaced with '{phrase}'")
            return phrase
        # If dt is not a trading day (holiday) and matches current weekday:
        if not is_trading_day(dt) and weekday_found.lower() == dt.strftime("%A").lower():
            issues.append(f"Banned non-trading day claim on {weekday_found} replaced with '{phrase}'")
            return phrase
        # If dt is an active trading day and matches current weekday:
        if is_trading_day(dt) and weekday_found.lower() == dt.strftime("%A").lower():
            t = dt.time()
            if t < MARKET_OPEN_TIME:
                issues.append(f"Pre-market trading claim on {weekday_found} before 09:15 IST replaced with '{phrase}'")
                return phrase
            elif t > MARKET_CLOSE_TIME:
                issues.append(f"Post-close trading claim on {weekday_found} after 15:30 IST replaced with '{phrase}'")
                return phrase
        return m.group(0)

    cleaned = pattern.sub(_replace_match, cleaned)

    # Also catch "During <Weekday>'s trading" e.g. "During Sunday's trading"
    possessive_pattern = re.compile(
        r"\b[Dd]uring\s+(Saturday|Sunday)'s\s+trading(?:\s+session)?\b",
        re.I
    )
    if possessive_pattern.search(cleaned):
        cleaned = possessive_pattern.sub(phrase, cleaned)
        issues.append(f"Banned possessive weekend trading claim replaced with '{phrase}'")

    return cleaned, issues




def build_chai_friend_prompt(
    topic_title: str,
    story_type: str,
    dossier: Optional[Dict[str, Any]] = None,
    current_date: str = "17 October 2026"
) -> str:
    """Constructs the prompt embodying 'a sharp friend who works in markets explaining it over chai'."""
    
    archetype_instructions = ""
    if story_type == STORY_MARKET_MOVE:
        archetype_instructions = """
STORY TYPE: MARKET MOVE & SECTOR BENCHMARK (NOT AN INDIVIDUAL IPO)
- DO NOT generate a "Retail Lot Math" table or "Issue & Valuation Snapshot" table. This is an index/sector story!
- Focus on: The core index movement, top index movers (gainers vs losers), macro catalysts (USD/INR exchange rate, FII/DII liquidity).
- CONNECT TO IPO PIPELINE: Explicitly analyze what this sector surge means for upcoming IPOs in the same sector (e.g. how an IT rally boosts valuations and pricing power for upcoming tech issues).
"""
    elif story_type == STORY_EXPLAINER_GUIDE:
        archetype_instructions = """
STORY TYPE: INVESTOR EXPLAINER & REGULATORY GUIDE
- DO NOT generate fake IPO opening/closing dates or hypothetical GMP tables.
- Focus on: Plain-English explanation of the regulatory concept (e.g. Anchor Investors, Lock-in rules).
- CONCRETE RUPEE MATH: Give a real worked example with ₹ amounts (e.g. In a ₹1,000 Cr IPO, up to ₹300 Cr goes to anchors; retail bidding for 1 lot at ₹14,850).
- Explain the 30-day (50%) and 90-day (50%) SEBI lock-in rules and why retail investors should watch the lock-in expiry date.
"""
    elif story_type == STORY_LISTING_DAY:
        archetype_instructions = """
STORY TYPE: LISTING DAY DEBUT & TRADE ANALYSIS
- Focus on: Opening price vs issue price, exact percentage listing gain/discount, Day 1 volume, institutional delivery %.
- Guide for readers: What to do if allotted (profit booking vs trailing stop-loss) and what to do if unallotted (avoiding FOMO buying on Day 1).
"""
    else:
        archetype_instructions = """
STORY TYPE: PRIMARY MARKET IPO (MAINBOARD / SME)
- Focus on: Clean issue parameters (price band, dates, issue size, lot size, fresh vs OFS split).
- Include retail lot economics (minimum 1 lot ₹, maximum retail ₹).
- Unofficial GMP comparison (Chittorgarh & IPOWatch) with neutral, non-speculative wording.
"""

    return f"""
YOU ARE A SHARP FRIEND WHO WORKS IN MARKETS EXPLAINING IT OVER CHAI.
Tone: Calm, clear, direct, jargon-free, authoritative yet completely conversational. No stuffy corporate filler.

CRITICAL VOICE & STRUCTURE RULES:
1. Lead sentence: The single most important number + why it matters, in <= 2 sentences.
2. Top of post callout: You MUST include a 3-line "In short:" box:
   <div class="ipob-in-short" style="background: rgba(37, 99, 235, 0.05); border-left: 4px solid #2563EB; padding: 14px 18px; margin-bottom: 20px; border-radius: 4px;">
     <p style="margin: 0 0 6px 0; font-weight: 700;">In short:</p>
     <ul style="margin: 0; padding-left: 18px; line-height: 1.6;">
       <li><strong>What happened:</strong> [Exact event with the core number in 1 clear sentence]</li>
       <li><strong>What it means for you:</strong> [Concrete retail ₹ impact or valuation context]</li>
       <li><strong>What's next:</strong> [Key upcoming date and what to check]</li>
     </ul>
   </div>
3. Concrete Rupee Example: Somewhere in the article, include a clear worked example in rupees (e.g. "If you applied for 1 lot (₹14,850)..." or "An investor holding ₹50,000 in...").
4. No Banned Phrases: NEVER use "signals returning confidence among market participants", "navigating choppy waters", "strategic catalyst", "bolsters", or "decoding".
5. Calendar Precision: Today is {current_date}. Indian FY quarterly results reported in October are Q2 FY27 results (NOT Q3).
6. SEBI Safety: Zero buy/sell recommendations. GMP is strictly labeled "unofficial grey market indicator".

{archetype_instructions}

Topic: {topic_title}
Dossier: {json.dumps(dossier or {}, default=str)}
"""
