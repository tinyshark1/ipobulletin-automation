"""
Date grounding for IPO articles (work order A4): every IPO date the article states (open, close, allotment, listing,
refund) must appear in the research dossier / source story or in the exchange feed. Dates are compared as
(month, day), in any common format: "6 October 2026", "October 6", "06-Oct-2026", "2026-10-06", "06/10/2026".
"""
from __future__ import annotations

import html as _html
import re
from typing import Dict, Iterable, List, Set, Tuple

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                      "nov", "dec"], 1)}
MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
PATTERNS = [
    (re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{MON}", re.I), "dm"),
    (re.compile(rf"\b{MON}\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", re.I), "md"),
    (re.compile(rf"\b(\d{{1,2}})-{MON}-\d{{2,4}}", re.I), "dm"),
    (re.compile(r"\b\d{4}-(\d{2})-(\d{2})\b"), "MD"),
    (re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-]\d{4}\b"), "DM"),
]
KEYWORDS = re.compile(r"\b(open\w*|clos\w*|allot\w*|list\w*|refund\w*|bidding|demat credit|anchor)\b", re.I)
Pair = Tuple[int, int]


def _pairs(text: str) -> Set[Pair]:
    out: Set[Pair] = set()
    for rx, kind in PATTERNS:
        for m in rx.finditer(text or ""):
            g = m.groups()
            try:
                if kind == "dm":
                    d, mon = int(g[0]), MONTHS[g[1][:3].lower()]
                elif kind == "md":
                    mon, d = MONTHS[g[0][:3].lower()], int(g[1])
                elif kind == "MD":
                    mon, d = int(g[0]), int(g[1])
                else:
                    d, mon = int(g[0]), int(g[1])
            except (KeyError, ValueError):
                continue
            if 1 <= mon <= 12 and 1 <= d <= 31:
                out.add((mon, d))
    return out


def all_dates(texts: Iterable[str]) -> Set[Pair]:
    out: Set[Pair] = set()
    for t in texts:
        out |= _pairs(_html.unescape(re.sub(r"<[^>]+>", " ", str(t or ""))))
    return out


_BYLINE_CARD_RE = re.compile(
    r'<div\s+class="ipob-editorial-byline-card"[\s\S]*?</div>\s*</div>\s*</div>',
    re.I,
)
_DATELINE_RE = re.compile(
    r"^\s*(?:MUMBAI(?:\s*/\s*NEW DELHI)?|NEW DELHI|BENGALURU|CHENNAI|KOLKATA)\s*,\s*"
    rf"(?:{MON}\s+\d{{1,2}}(?:st|nd|rd|th)?|\d{{1,2}}(?:st|nd|rd|th)?\s+{MON})(?:\s*,?\s*\d{{4}})?\s*[—–-]+\s*",
    re.I,
)


def _segments(content_html: str) -> List[str]:
    """Paragraphs, list items and table rows as lines; sentences within them."""
    h = re.sub(r"<(script|style)\b.*?</\1>", " ", content_html or "", flags=re.S | re.I)
    h = _BYLINE_CARD_RE.sub(" ", h)
    h = re.sub(r"</t[dh]>", " | ", h, flags=re.I)
    h = re.sub(r"</(p|li|tr|h\d|div)>|<br\s*/?>", "\n", h, flags=re.I)
    text = _html.unescape(re.sub(r"<[^>]+>", " ", h))
    segs = []
    for line in text.split("\n"):
        cleaned_line = _DATELINE_RE.sub("", line).strip()
        if cleaned_line:
            segs += [s for s in re.split(r"(?<=[.;])\s+", cleaned_line) if s.strip()]
    return segs


def article_ipo_dates(content_html: str) -> Set[Pair]:
    """(month, day) pairs stated next to an IPO milestone word (open / close / allotment / listing / refund)."""
    out: Set[Pair] = set()
    for seg in _segments(content_html):
        if KEYWORDS.search(seg):
            out |= _pairs(seg)
    return out


def ungrounded(content_html: str, source_texts: Iterable[str], feed_dates: Iterable[str] = ()) -> List[str]:
    """IPO dates in the article that no source states, as '6 Oct' strings (empty list = all grounded)."""
    known = all_dates(source_texts) | all_dates(feed_dates)
    names = list(MONTHS)
    return [f"{d} {names[m - 1].title()}" for m, d in sorted(article_ipo_dates(content_html) - known)]
