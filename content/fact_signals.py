"""
IPO "milestone facts" in an article: GMP, subscription, price band / dates, allotment and listing.

Used to tell a real update from a rewrite of the same story: a post about an IPO that already has coverage
only adds something when it carries a fact the earlier posts did not (tools/find_duplicate_posts.py; the
publishing quality gate). Values are normalised so "₹1,180" and "Rs 1180" compare equal.
"""
from __future__ import annotations

import html
import re
from typing import Dict, Iterable, Set

CATEGORIES = ("gmp", "subscription", "price_band", "dates", "allotment", "listing")
MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
NUM = r"([\d,]+(?:\.\d+)?)"
RS = r"(?:₹|rs\.?|inr)\s?"

PATTERNS = {
    "gmp": [
        rf"(?:gmp|grey[- ]market premium)[^.₹\d]{{0,40}}{RS}{NUM}",
        rf"(?:gmp|grey[- ]market premium)[^.%\d]{{0,40}}{NUM}\s?%",
    ],
    "subscription": [
        rf"subscribed\s+(?:by\s+|at\s+)?{NUM}\s*(?:x|times)\b",
        rf"{NUM}\s*(?:x|times)\s+(?:over)?subscri",
        r"subscription[^.]{0,20}day\s*(\d)",
        r"\b(fully|under)[- ]subscribed",
    ],
    "price_band": [rf"price band[^.]{{0,40}}?{RS}{NUM}\s*(?:-|–|to)\s*(?:{RS})?{NUM}"],
    "dates": [rf"\b(open|close|list|allot)\w*\s+(?:on\s+)?(?:\w+day,?\s+)?(\d{{1,2}})\s+{MONTH}"],
    "allotment": [
        r"allotment\s+(?:status\s+)?(?:is\s+)?(out|finali[sz]ed|announced|declared)",
        r"basis of allotment\s+(?:is\s+)?(out|finali[sz]ed|announced|declared|done)",
        r"\b1[- ]in[- ](\d+)\b",
    ],
    "listing": [
        rf"(?:list(?:s|ed|ing)|debut\w*)\s+(?:price\s+)?(?:at|of)\s+(?:a\s+)?{RS}{NUM}",
        rf"(?:list(?:s|ed|ing)|debut\w*)[^.]{{0,40}}?(premium|discount)\s+of\s+{NUM}\s?%",
        r"\b(flat) (?:listing|debut)",
    ],
}
_COMPILED = {c: [re.compile(p, re.I) for p in ps] for c, ps in PATTERNS.items()}


def plain(text: str) -> str:
    text = re.sub(r"<(script|style|noscript|svg)\b.*?</\1>|<!--.*?-->", " ", text or "", flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def _norm(groups: Iterable[str]) -> str:
    out = []
    for g in groups:
        if g is None:
            continue
        g = g.lower().replace(",", "")
        try:
            g = f"{float(g):g}"
        except ValueError:
            g = g[:3] if g.isalpha() and len(g) > 3 and g[:3] in "janfebmaraprmayjunjulaugsepoctnovdec" else g
        out.append(g)
    return ":".join(out) or "yes"


def facts(text: str) -> Dict[str, Set[str]]:
    """{category: {normalised value, ...}} for the milestone facts found in an article (HTML or text)."""
    t = plain(text)
    found: Dict[str, Set[str]] = {}
    for cat, pats in _COMPILED.items():
        for i, p in enumerate(pats):
            for m in p.finditer(t):
                found.setdefault(cat, set()).add(f"{i}:{_norm(m.groups())}")
    return found


def new_facts(candidate: Dict[str, Set[str]], earlier: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    """Facts in candidate that none of the earlier coverage had."""
    return {c: v - earlier.get(c, set()) for c, v in candidate.items() if v - earlier.get(c, set())}


def merge(*fs: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    out: Dict[str, Set[str]] = {}
    for f in fs:
        for c, v in f.items():
            out.setdefault(c, set()).update(v)
    return out
