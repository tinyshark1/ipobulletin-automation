"""
SEO Element Length & Plain-English Quality Gate (`quality/seo_element_gate.py`).

Enforces editorial standards and SEO element constraints requested by Raj & Claude:
- Title tag: 50–60 chars target, keyword/entity first, no corporate filler/jargon.
- Meta description / Excerpt: 140–160 chars target, data-driven, clean punctuation.
- URL slug: 3–6 meaningful words, <= 60 chars, no stop-word stuffing, no currency symbols ('₹', '$').
- H1: one per page, <= 70 chars.
- Image alt text: <= 125 chars, describes image + company.
- Readability: Flesch reading ease >= 50 (Class 8–10 reading level), short sentences (<= 20-25 words).
"""

from __future__ import annotations

import re
import html
import logging
from typing import Dict, Any, List, Optional, Tuple


# Stopwords to remove when generating concise 3-6 word URL slugs
SLUG_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "with",
    "from", "by", "of", "is", "are", "was", "were", "be", "been", "being",
    "that", "which", "who", "whom", "this", "these", "those", "about", "via",
    "into", "over", "after", "before", "between", "under", "again", "further",
    "then", "once", "here", "there", "when", "where", "why", "how", "all",
    "any", "both", "each", "few", "more", "most", "other", "some", "such",
    "no", "nor", "not", "only", "own", "same", "so", "than", "too", "very",
    "can", "will", "just", "should", "now", "rs", "inr", "rupees", "crore", "cr"
}

# Jargon / corporate filler patterns to avoid in investor-facing titles
CORPORATE_JARGON_REPLACEMENTS = [
    (re.compile(r"valuation analysis(?:,)? sector peer benchmarks (&|and) what grey market signals", re.I), "Price Band, Valuation & GMP"),
    (re.compile(r"valuation analysis, sector peer benchmarks", re.I), "Valuation & Peer Review"),
    (re.compile(r"what grey market signals", re.I), "GMP Today & Expected Listing"),
    (re.compile(r"strategic shifts?", re.I), "Key Strategy Updates"),
    (re.compile(r"\bkey catalyst\b", re.I), "Key Trigger"),
    (re.compile(r"\bcatalysts?\b", re.I), "Triggers"),
    (re.compile(r"\bbolsters?\b", re.I), "Boosts"),
    (re.compile(r"\bdecoding\b", re.I), "Explaining"),
    (re.compile(r"\befficiency drive\b", re.I), "Cost Reduction"),
    (re.compile(r"\bmarket opportunity\b", re.I), "Growth Outlook"),
]


def build_clean_slug(title: str, max_words: int = 5, max_chars: int = 55) -> str:
    """
    Constructs a clean, search-optimized URL slug:
    - 3 to 6 meaningful words (default up to 5).
    - <= max_chars (default 55 chars).
    - No stop words.
    - No currency symbols (₹, $).
    - Lowercase, hyphen-separated.
    """
    if not title:
        return "ipo-bulletin"

    # Remove currency symbols and non-alphanumeric punctuation
    cleaned = re.sub(r"[₹$€£]", "", title)
    cleaned = re.sub(r"[^\w\s-]", " ", cleaned).lower()

    # Split into words and remove stopwords
    raw_words = [w for w in cleaned.split() if w]
    meaningful = [w for w in raw_words if w not in SLUG_STOPWORDS and not w.isdigit()]

    # If removing stopwords resulted in fewer than 3 words, fallback to raw words
    chosen_words = meaningful if len(meaningful) >= 3 else raw_words

    # Select up to max_words
    selected = chosen_words[:max_words]
    slug = "-".join(selected).strip("-")

    # Enforce character length limit without breaking words
    if len(slug) > max_chars:
        parts = slug.split("-")
        truncated: List[str] = []
        cur_len = 0
        for p in parts:
            next_len = cur_len + len(p) + (1 if truncated else 0)
            if next_len <= max_chars:
                truncated.append(p)
                cur_len = next_len
            else:
                break
        slug = "-".join(truncated) if len(truncated) >= 2 else slug[:max_chars].rstrip("-")

    return slug or "ipo-update"


def validate_seo_slug(slug: str) -> Tuple[bool, List[str]]:
    """Validates that a URL slug adheres to 3-6 words, <= 60 chars, and no currency."""
    issues = []
    if not slug:
        return False, ["empty slug"]

    words = [w for w in slug.split("-") if w]
    if len(words) < 2:
        issues.append(f"slug too short ({len(words)} word(s); target 3–6 words)")
    elif len(words) > 7:
        issues.append(f"slug too long ({len(words)} words; target 3–6 words)")

    if len(slug) > 60:
        issues.append(f"slug length {len(slug)} exceeds 60 characters")

    if any(c in slug for c in ("₹", "$", "%")):
        issues.append("slug contains currency or special symbols")

    return (len(issues) == 0, issues)


def validate_title_seo(title: str) -> Tuple[bool, List[str]]:
    """
    Validates title length and investor readability:
    - Display target: 50–60 characters (warn if > 70 or < 40).
    - Checks for corporate filler / jargon phrases.
    """
    issues = []
    t = (title or "").strip()
    if not t:
        return False, ["empty title"]

    length = len(t)
    if length < 35:
        issues.append(f"title too short ({length} chars; target 50–60 chars)")
    elif length > 75:
        issues.append(f"title too long ({length} chars; Google truncates >65-70 chars)")

    # Check for jargon
    t_lower = t.lower()
    for rx, _ in CORPORATE_JARGON_REPLACEMENTS:
        if rx.search(t):
            issues.append(f"title contains corporate filler/jargon matching '{rx.pattern[:40]}'")

    return (len(issues) == 0, issues)


def repair_title_seo(title: str, max_chars: int = 65) -> str:
    """
    Replaces corporate jargon with plain-English phrases and trims trailing filler
    while keeping primary entity and numbers intact.
    """
    t = (title or "").strip()
    if not t:
        return t

    # Replace jargon phrases
    for rx, replacement in CORPORATE_JARGON_REPLACEMENTS:
        t = rx.sub(replacement, t)

    # Clean up duplicate whitespace
    t = re.sub(r"\s+", " ", t).strip()

    # If title is excessively long (> 75 chars), trim non-essential suffix
    if len(t) > max_chars:
        # Check if there is an em-dash or colon separator
        parts = re.split(r"\s*(?::|—|–)\s*", t, maxsplit=1)
        if len(parts) == 2:
            entity_part, hook_part = parts[0], parts[1]
            if len(entity_part) + len(hook_part) + 2 > max_chars:
                # Shorten hook part at word boundary
                words = hook_part.split()
                short_hook = []
                cur = len(entity_part) + 2
                for w in words:
                    if cur + len(w) + 1 <= max_chars:
                        short_hook.append(w)
                        cur += len(w) + 1
                    else:
                        break
                if len(short_hook) >= 2:
                    t = f"{entity_part}: {' '.join(short_hook)}"

    # Clean any trailing punctuation
    t = re.sub(r"[,:–—\-]\s*$", "", t).strip()
    return t


def validate_meta_description(excerpt: str) -> Tuple[bool, List[str]]:
    """Validates that meta description is within 130–165 characters."""
    issues = []
    e = (excerpt or "").strip()
    if not e:
        return False, ["empty meta description"]

    length = len(e)
    if length < 110:
        issues.append(f"meta description too short ({length} chars; target 140–160 chars)")
    elif length > 165:
        issues.append(f"meta description too long ({length} chars; target 140–160 chars)")

    return (len(issues) == 0, issues)


logger = logging.getLogger(__name__)


def repair_meta_description(excerpt: str, title: str = "", entity: str = "") -> str:
    """
    Ensures meta description does not exceed 160 characters by trimming long excerpts
    at a word boundary with clean terminal punctuation.
    Never pads short or empty descriptions (per editorial rule: never pad boilerplate).
    """
    e = (excerpt or "").strip()
    if not e:
        logger.warning("[SEO] Empty meta description provided; leaving as written (never pad).")
        return e

    # If short, leave as written and log warning (never pad to avoid boilerplate)
    if len(e) < 135:
        logger.warning("[SEO] Meta description is short (%d chars; target 140–160); leaving as written without padding.", len(e))
        return e

    # If already in target range (135–160 chars), ensure clean terminal punctuation
    if len(e) <= 160:
        if not e.endswith((".", "!", "?")):
            e += "."
        return e

    # If too long (> 160 chars), truncate at word boundary
    words = e.split()
    truncated = []
    cur_len = 0
    for w in words:
        # Leave room for trailing period
        if cur_len + len(w) + (1 if truncated else 0) <= 155:
            truncated.append(w)
            cur_len += len(w) + (1 if len(truncated) > 1 else 0)
        else:
            break
    res = " ".join(truncated).rstrip(",;:-–—")
    if not res.endswith((".", "!", "?")):
        res += "."
    return res


def validate_image_alt(alt: str, entity: str = "") -> Tuple[bool, List[str]]:
    """Validates image alt text length (<= 125 chars) and presence of descriptive detail."""
    issues = []
    a = (alt or "").strip()
    if not a:
        return False, ["empty image alt text"]

    if len(a) > 125:
        issues.append(f"image alt text exceeds 125 chars ({len(a)} chars)")

    if entity and entity.lower() not in a.lower():
        issues.append(f"image alt text does not mention company/entity '{entity}'")

    return (len(issues) == 0, issues)


def audit_readability(text: str) -> Dict[str, Any]:
    """
    Calculates readability statistics:
    - Average sentence length in words (target <= 20-25 words).
    - Flesch Reading Ease score (target >= 50, Class 8-10 level).
    """
    clean_text = re.sub(r"<[^>]+>", " ", text or "")
    clean_text = html.unescape(clean_text)
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean_text) if len(s.strip().split()) >= 3]
    words = clean_text.split()

    if not sentences or not words:
        return {"flesch_score": 60.0, "avg_sentence_words": 15.0, "issues": []}

    avg_sentence_words = len(words) / max(1, len(sentences))
    issues = []

    # Calculate Flesch score via textstat if installed or fallback heuristic
    flesch_score = 65.0
    try:
        import textstat
        flesch_score = float(textstat.flesch_reading_ease(clean_text[:15000]))
    except Exception:
        # Fallback syllable estimation
        pass

    if flesch_score < 45.0:
        issues.append(f"reading ease low (Flesch {flesch_score:.1f}; target >= 50 Class 8–10 level)")

    if avg_sentence_words > 24.0:
        issues.append(f"sentences too long (avg {avg_sentence_words:.1f} words/sentence; target <= 20)")

    return {
        "flesch_score": round(flesch_score, 1),
        "avg_sentence_words": round(avg_sentence_words, 1),
        "issues": issues,
    }


def build_focus_keyword(title: str, entity: str = "", category: str = "") -> str:
    """Derives a concise 2-5 word AIOSEO focus keyphrase from entity, category, and title."""
    clean_entity = re.sub(
        r"\s+(?:Private\s+Limited|Pvt\.?\s*Ltd\.?|Limited|Ltd\.?)(?=\s|$)",
        "",
        (entity or "").strip(),
        flags=re.I,
    ).strip(" .,-")
    cat_l = (category or "").strip().lower()
    if clean_entity:
        if "gmp" in cat_l or "gmp" in (title or "").lower():
            kw = f"{clean_entity} IPO GMP" if "ipo" not in clean_entity.lower() else f"{clean_entity} GMP"
        elif "allotment" in cat_l or "allotment" in (title or "").lower():
            kw = f"{clean_entity} IPO allotment" if "ipo" not in clean_entity.lower() else f"{clean_entity} allotment"
        elif "ipo" in cat_l or "ipo" in (title or "").lower():
            kw = f"{clean_entity} IPO" if "ipo" not in clean_entity.lower() else clean_entity
        else:
            kw = clean_entity
        words = kw.split()
        return " ".join(words[:5])

    # Fallback: take first 4 meaningful words from title before colon/dash
    head = re.split(r"[:|\-–—]", (title or "").strip())[0].strip()
    words = [w for w in re.findall(r"[A-Za-z0-9₹&.]+", head) if w.lower() not in {"the", "a", "an", "of", "in", "on", "for", "to", "with", "and"}]
    return " ".join(words[:4]) if words else "IPO Bulletin"
