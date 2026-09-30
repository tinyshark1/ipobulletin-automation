"""
spaCy fallback for company-name extraction from headlines.

research/verifier.extract_entity_name() runs its regex rules first; this module is only asked when
they return nothing (run_pipeline then logged "Could not extract valid company entity from title").
So every title that already worked keeps exactly the same result.

1. Rules layer: take the headline subject (text before ':'; the part after it when the head is a
   generic label such as "Market Movers Today"), drop framing words ("Why ... Shares Are Surging",
   "Share Price Today", "IPO", "GMP", "Q1 Results", "Block Deal", ...) and normalise Limited/Ltd.
2. spaCy (en_core_web_sm): the first ORG entity in the subject that is not a market/index/country
   word; else the leading run of proper nouns (e.g. "Vikram Solar", which the model tags as PERSON).
3. If spaCy or the model is not installed, or ENTITY_SPACY=off, this returns "" and the pipeline
   behaves exactly as before.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache
from typing import Optional

MODEL = "en_core_web_sm"

GENERIC_HEAD = re.compile(
    r"^(?:market movers(?: today)?|buzzing stocks?|stocks? (?:in the news|to watch)|market trading guide|"
    r"hot stocks?|trending on dalal street|market news|breaking news|ipo alert)$", re.I)

# A candidate containing any of these is a market, index, theme or regulator, not a company.
MARKET_WORDS = {
    "bse", "nse", "sensex", "nifty", "dow", "nasdaq", "s&p", "stoxx", "asean", "market", "markets", "midcap",
    "midcaps", "smallcap", "small-cap", "penny", "portfolio", "valuation", "breakouts", "liquidity", "flows",
    "yields", "bond", "bonds", "sector", "stocks", "shares", "ipo", "ipos", "gmp", "fii", "dii", "rbi", "sebi",
    "holiday", "yen",
}
# Place / nationality words: generic only when the whole candidate is made of them ("India", "US"),
# not inside a company name ("Coal India", "State Bank of India").
PLACE_WORDS = {"india", "indian", "us", "usa", "uk", "national", "japanese", "korean", "south", "global", "of", "and", "&"}

_FRAME_PATTERNS = [
    r"^(?:why|how|what|decoding|inside)\s+(?:the\s+|these\s+|it[’']s\s+)?",
]
_CUT_PATTERNS = [
    r"\s+share\s+price(?:\s+today)?\b.*$",
    r"\s+(?:shares?|stocks?)(?!\s+exchange)\b.*$",
    r"\s+(?:is|are|was|were|has|have)\s+\w+ing\b.*$",
    r"\s+(?:ipo|gmp|fpo|ofs|q[1-4](?:\s*fy\d+)?\s+results|results|block\s+deal|credit\s+upgrade|"
    r"anchor\s+allocation|(?:green\s+)?bond\s+issue|deal|order)\b.*$",
    r"\s+(?:dropped|drops|upgrades|settles?|leads?|offloads|triggers|signals?|rebounds?|slumps?)\b.*$",
]


def headline_subject(title: str) -> str:
    """Rules layer: the part of the headline that names the subject, with framing words removed."""
    parts = [p.strip() for p in re.split(r"\s*[:|–—]\s*", title or "") if p.strip()]
    if not parts:
        return ""
    head = parts[0]
    if GENERIC_HEAD.match(head) and len(parts) > 1:
        head = parts[1]
    s = head
    for p in _FRAME_PATTERNS:
        s = re.sub(p, "", s, flags=re.I)
    for p in _CUT_PATTERNS:
        s = re.sub(p, "", s, flags=re.I)
    return s.strip(" ,&-")


def normalise(name: str) -> str:
    n = re.sub(r"\b(?:Limited|Ltd|Pvt|Private)\.?(?=\s|$)", "", name or "", flags=re.I)
    n = re.sub(r"\s+(?:&|and)\s*$", "", n.strip(), flags=re.I)
    return " ".join(n.strip(" ,&-").split())


def is_generic(name: str) -> bool:
    words = {w.lower() for w in re.findall(r"[A-Za-z&-]+", name)}
    if not words or not re.search(r"[A-Za-z]{2,}", name):
        return True
    return bool(words & MARKET_WORDS) or words <= PLACE_WORDS


@lru_cache(maxsize=1)
def _nlp():
    if os.getenv("ENTITY_SPACY", "on").lower() in ("off", "0", "false", "no"):
        return None
    try:
        import spacy
        return spacy.load(MODEL, disable=["lemmatizer"])
    except Exception as e:  # spaCy or the model not installed
        print(f"[ENTITY] spaCy unavailable ({type(e).__name__}); using regex extraction only")
        return None


def extract_entity_nlp(title: str) -> str:
    """Company name from a headline via rules + spaCy, or "" when none is found / spaCy is unavailable."""
    if not title or "holiday" in title.lower():
        return ""
    nlp = _nlp()
    if nlp is None:
        return ""
    subject = headline_subject(title)
    if not subject:
        return ""
    doc = nlp(subject)
    # Leading proper-noun run, joined through "&", "and", "of" (e.g. "Sterling and Wilson").
    run_end = 0
    for i, tok in enumerate(doc):
        if tok.pos_ == "PROPN" or tok.ent_type_ == "ORG" or (run_end and tok.text.lower() in ("&", "and", "of")):
            run_end = i + 1
        else:
            break
    run = normalise(doc[:run_end].text) if run_end else ""
    orgs = [e for e in doc.ents if e.label_ == "ORG"]
    candidates = []
    if orgs and orgs[0].start == 0:
        first_org = normalise(orgs[0].text)
        candidates.append(run if run.startswith(first_org) and len(run) > len(first_org) else first_org)
    candidates.append(run)
    candidates += [normalise(e.text) for e in orgs]
    for cand in candidates:
        if cand and not is_generic(cand):
            return cand
    return ""
