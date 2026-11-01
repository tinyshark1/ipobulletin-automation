"""
IPO Bulletin - Pre-publish Quality & Compliance Gate
====================================================
Runs on every generated article *after* it is written and *before* it is sent to
WordPress. It does three things:

1. AUTO-FIX (safe, mechanical clean-ups; the article is still published):
   - removes "Investment Verdict / Suitable For / Key Watch Point" boxes
   - removes "Fact Checked & Verified / 7-source / Editorial Integrity" claims
   - removes placeholder peer tables ("Peer A", "Pending verification")
   - rewrites "Should investors apply for X?" -> "What should investors check before applying for X?"
   - "Sources cross-checked" -> "Sources referenced"

2. CHECK (anything found here sends the post to WordPress as a DRAFT for a human
   to look at, instead of publishing it live):
   - advice language still present ("we recommend", "investors should subscribe", ...)
   - stale news: the source story is older than FRESH_HOURS, or the article's
     dateline / "today" dates are in the past
   - fact mismatch against IPO Bulletin's own API (price band, lot size,
     open/close dates) for the IPO the article is about
   - leftover template junk ("undefined", "None", "{{", "[Company]", "TBD")
   - no SEBI / "not investment advice" disclaimer

3. BLOCK (the post is skipped entirely):
   - near-duplicate of a recently published title
   - empty or tiny article after the clean-up

Every decision is appended to data/quality_log.jsonl so the weekly report can
show what was fixed, drafted or blocked and why.

Environment variables
---------------------
QUALITY_GATE        "on" (default) / "off"
FRESH_HOURS         max age of the source story in hours (default 36)
IPOB_API_URL        default https://api.ipobulletin.com
IPOB_API_KEY        optional X-API-Key (avoids the free-tier daily limit)
GATE_STRICT         "on" -> checks reject instead of draft (default off)
"""
from __future__ import annotations

import datetime as _dt
import difflib
import json
import os
import re
import time
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from bs4 import BeautifulSoup  # in requirements.txt
except Exception:  # pragma: no cover
    BeautifulSoup = None  # type: ignore

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_FILE = DATA_DIR / "quality_log.jsonl"
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"], 1)}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})
MONTHS["sept"] = 9


@dataclass
class GateResult:
    status: str                      # "publish" | "draft" | "reject"
    html: str
    title: str = ""
    fixes: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)
    blocks: List[str] = field(default_factory=list)

    def summary(self) -> str:
        parts = [f"status={self.status}"]
        if self.fixes:
            parts.append("fixed: " + "; ".join(self.fixes))
        if self.issues:
            parts.append("needs review: " + "; ".join(self.issues))
        if self.blocks:
            parts.append("blocked: " + "; ".join(self.blocks))
        return " | ".join(parts)


# --------------------------------------------------------------------------------------
# 1. Auto-fix
# --------------------------------------------------------------------------------------
VERDICT_RE = re.compile(r"Verdict|Suitable For\s*:|Key Watch Point", re.I)
CLAIM_RE = re.compile(r"Fact[- ]Checked|7[- ]Source|seven[- ]source|Editorial Integrity|Corroborated across \d+", re.I)
PLACEHOLDER_TABLE_RE = re.compile(r"ending verification|\bPeer [A-Z]\b|Sector (?:SME )?Peers|Comparable [A-Za-z/ ]*Peer", re.I)


def _text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el is not None else ""


def auto_fix(html: str) -> Tuple[str, List[str]]:
    fixes: List[str] = []
    # fix malformed style attributes (e.g. background- color -> background-color)
    malformed_bg = len(re.findall(r"background-\s+color\s*:", html, re.I))
    if malformed_bg:
        html = re.sub(r"background-\s+color\s*:", "background-color:", html, flags=re.I)
        fixes.append(f"sanitized {malformed_bg} malformed background- color style attribute(s)")
    for prop in ["image", "size", "weight", "radius"]:
        p_count = len(re.findall(rf"(?:background|font|border)-\s+{prop}\s*:", html, re.I))
        if p_count:
            html = re.sub(rf"(background|font|border)-\s+{prop}\s*:", rf"\1-{prop}:", html, flags=re.I)
            fixes.append(f"sanitized {p_count} malformed style property attribute(s)")

    if BeautifulSoup is None or not html:
        return html, fixes
    soup = BeautifulSoup(html, "html.parser")

    # verdict boxes (a small block whose heading/first line mentions "Verdict") and "Suitable For" lines
    removed = 0
    for el in soup.find_all(["div", "section", "aside", "blockquote"]):
        if el.find("script"):
            continue
        t = _text(el)
        first = el.find(["h2", "h3", "h4", "p", "strong"])
        if len(t) < 2500 and (("Suitable For:" in t) or (first is not None and "verdict" in _text(first).lower()[:80])):
            el.decompose()
            removed += 1
    for h in soup.find_all(["h2", "h3", "h4"]):
        if h.parent is None:
            continue
        if "verdict" in _text(h).lower():
            sib = h.find_next_sibling()
            h.decompose()
            removed += 1
            while sib is not None and sib.name not in ("h1", "h2", "h3"):
                nxt = sib.find_next_sibling()
                sib.decompose()
                sib = nxt
    for p in soup.find_all(["p", "li"]):
        if p.parent is not None and re.search(r"Suitable For\s*:|Key Watch Point\s*:", _text(p)):
            p.decompose()
            removed += 1
    if removed:
        fixes.append(f"removed {removed} investment-verdict element(s)")

    # fact-check / verification claims
    removed = 0
    for el in soup.find_all(class_=re.compile("editorial-review-badge|fact-check", re.I)):
        el.decompose()
        removed += 1
    for el in soup.find_all(["span", "strong", "p", "div", "li"]):
        if el.parent is None or el.find("script"):
            continue
        t = _text(el)
        if CLAIM_RE.search(t) and len(t) < 400:
            el.decompose()
            removed += 1
    if removed:
        fixes.append(f"removed {removed} unsupported verification claim(s)")

    # placeholder peer tables (+ their heading/intro/source line)
    removed = 0
    for tb in soup.find_all("table"):
        if tb.parent is None or not PLACEHOLDER_TABLE_RE.search(_text(tb)):
            continue
        top = tb
        while top.parent is not None and top.parent.name not in ("[document]", "body", "article") and top.parent.name == "div" and len(top.parent.find_all("table")) == 1:
            top = top.parent
        prev = top.find_previous_sibling()
        nxt = top.find_next_sibling()
        if nxt is not None and nxt.name == "p" and "peer valuation data" in _text(nxt).lower():
            nxt.decompose()
        if prev is not None and prev.name == "p" and re.search(r"peer|valuation|comparable", _text(prev), re.I) and len(_text(prev)) < 500:
            prev2 = prev.find_previous_sibling()
            prev.decompose()
            prev = prev2
        if prev is not None and prev.name in ("h2", "h3", "h4") and re.search(r"peer|valuation", _text(prev), re.I):
            prev.decompose()
        top.decompose()
        removed += 1
    if removed:
        fixes.append(f"removed {removed} placeholder peer table(s)")

    out = str(soup)
    new = re.sub(r"Should (?:retail |HNI )?investors apply for ([^?<]+)\?",
                 r"What should investors check before applying for \1?", out, flags=re.I)
    new = re.sub(r"Should investors (buy|sell|hold|subscribe to) ([^?<]+)\?",
                 r"What should investors know about \2?", new, flags=re.I)
    if new != out:
        fixes.append("reworded advice-style FAQ question(s)")
    new2 = new.replace("Sources cross-checked for this article:", "Sources referenced:")
    if new2 != new:
        fixes.append("renamed 'Sources cross-checked' to 'Sources referenced'")
    # public byline: brand name instead of a personal name
    brand = os.getenv("PUBLIC_AUTHOR_NAME", "Team IPO Bulletin")
    names = [n.strip() for n in os.getenv("HIDE_AUTHOR_NAMES", "Raj Verma,Raj K Verma").split(",") if n.strip()]
    new3 = new2
    for n in names:
        new3 = new3.replace(n, brand)
    new3 = re.sub(r"https?://ipobulletin\.com/author/[a-z0-9-]+/?", "https://ipobulletin.com/about-us/", new3)
    new3 = new3.replace("Founder &amp; Lead Financial Editor", "Editorial Team").replace("Founder & Lead Financial Editor", "Editorial Team")
    if new3 != new2:
        fixes.append(f"byline set to '{brand}'")
    new4 = re.sub(
        r"\b(?:In conclusion,\s*|In the dynamic world of finance,\s*|In today's fast-paced financial landscape,\s*|It is worth noting that\s+)",
        "",
        new3,
        flags=re.I,
    )
    if new4 != new3:
        fixes.append("removed AI filler transition(s)")
    return new4, fixes


# --------------------------------------------------------------------------------------
# 2. Checks
# --------------------------------------------------------------------------------------
ADVICE_PATTERNS = [
    r"\bwe (?:strongly )?recommend\b", r"\bour (?:recommendation|advice|view is to)\b",
    r"\binvestors should (?:subscribe|apply|buy|sell|avoid|book profits)\b",
    r"\b(?:must|should) (?:subscribe|apply) (?:to|for) (?:this|the) ipo\b",
    r"\bsure[- ]shot\b", r"\bguaranteed (?:returns|listing gains|profit)\b", r"\brisk[- ]free (?:returns|profit)\b",
    r"\b(?:strong )?(?:buy|sell|subscribe|avoid) rating from ipo bulletin\b",
    r"\b(?:multibagger|jackpot ipo|blockbuster listing guaranteed|mouth-watering returns|no-brainer investment)\b",
    r"\b100%\s+profit\b",
]
JUNK_PATTERNS = [r"\bundefined\b", r">\s*None\s*<", r"\{\{", r"\}\}", r"\[Company\]", r"\[IPO Name\]", r"\bTBD\b",
                 r"\bLorem ipsum\b", r"\bINSERT\b", r"\bNaN\b"]
DISCLAIMER_RE = re.compile(r"not (?:an? )?(?:investment|financial) advice|do(?:es)? not constitute [^.]{0,40}advice|SEBI[- ]registered|(?:informational|educational)(?: and educational)? purposes", re.I)


def load_skill_banned_phrases() -> List[str]:
    """Reads banned_phrases.txt from skills/fintech-editorial-writer/ (or .agent/skills/)."""
    for rel in (("skills", "fintech-editorial-writer", "banned_phrases.txt"),
                (".agent", "skills", "fintech-editorial-writer", "banned_phrases.txt")):
        p = BASE_DIR.joinpath(*rel)
        if p.is_file():
            try:
                return [
                    line.strip()
                    for line in p.read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.lstrip().startswith("#")
                ]
            except Exception:
                return []
    return []


def find_banned_phrases(text: str) -> List[str]:
    """Returns any phrases from banned_phrases.txt present in text (case-insensitive)."""
    low = (text or "").lower()
    return [phrase for phrase in load_skill_banned_phrases() if phrase.lower() in low]


def find_advice(text: str) -> List[str]:
    hits = []
    for p in ADVICE_PATTERNS:
        m = re.search(p, text, re.I)
        if m:
            hits.append(m.group(0))
    return hits


def find_junk(html: str) -> List[str]:
    html = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html, flags=re.I)
    return [p for p in JUNK_PATTERNS if re.search(p, html)]


def _parse_item_date(item: Dict[str, Any]) -> Optional[_dt.datetime]:
    for k in ("published", "published_at", "pubDate", "pub_date", "date", "published_parsed", "timestamp"):
        v = item.get(k)
        if not v:
            continue
        try:
            if isinstance(v, (int, float)):
                return _dt.datetime.fromtimestamp(float(v), tz=_dt.timezone.utc)
            if isinstance(v, time.struct_time):
                return _dt.datetime(*v[:6], tzinfo=_dt.timezone.utc)
            if isinstance(v, _dt.datetime):
                return v if v.tzinfo else v.replace(tzinfo=IST)
            s = str(v).strip()
            try:
                return parsedate_to_datetime(s)
            except Exception:
                pass
            d = _dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=IST)
        except Exception:
            continue
    return None


DATE_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?),?\s+(20\d\d)\b"
    r"|\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)\b",
    re.I)


def find_dates(text: str) -> List[Tuple[_dt.date, int]]:
    out = []
    for m in DATE_RE.finditer(text):
        try:
            if m.group(1):
                d = _dt.date(int(m.group(3)), MONTHS[m.group(2).lower()[:3] if m.group(2).lower()[:4] != "sept" else "sept"], int(m.group(1)))
            else:
                d = _dt.date(int(m.group(6)), MONTHS[m.group(4).lower()[:3] if m.group(4).lower()[:4] != "sept" else "sept"], int(m.group(5)))
            out.append((d, m.start()))
        except Exception:
            continue
    return out


def check_freshness(title: str, text: str, item: Dict[str, Any], now: _dt.datetime) -> List[str]:
    issues = []
    fresh_hours = float(os.getenv("FRESH_HOURS", "36"))
    src = item.get("source", "")
    is_evergreen = bool(item.get("evergreen")) or "fallback" in str(src).lower()
    d = _parse_item_date(item)
    if d is not None and not is_evergreen:
        age_h = (now - d.astimezone(now.tzinfo)).total_seconds() / 3600
        if age_h > fresh_hours:
            issues.append(f"source story is {age_h:.0f} hours old (limit {fresh_hours:.0f})")
    today = now.astimezone(IST).date()
    # dateline in the first 400 characters, e.g. "MUMBAI / NEW DELHI, SEPTEMBER 26, 2026"
    head = text[:400]
    for dt, _ in find_dates(head)[:1]:
        if (today - dt).days > 2:
            issues.append(f"dateline {dt.isoformat()} is {(today - dt).days} days old")
    # "today"/"tomorrow" sentences that carry a past date
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if re.search(r"\b(today|tomorrow|this week|opens on|will open|will list|set to list)\b", sent, re.I):
            for dt, _ in find_dates(sent):
                if (today - dt).days > 1:
                    issues.append(f"'{sent[:70]}...' refers to {dt.isoformat()} as upcoming/current")
                    break
    # a year in the title that is not this year or last year
    for y in re.findall(r"\b(20\d\d)\b", title):
        if int(y) < today.year - 1:
            issues.append(f"title mentions {y}")
    return issues


# ---- fact check against our own IPO database -------------------------------------------
_API_CACHE: Dict[str, Tuple[float, Any]] = {}


def _api_get(path: str, ttl: int = 900) -> Any:
    import urllib.request
    base = os.getenv("IPOB_API_URL", "https://api.ipobulletin.com").rstrip("/")
    key = base + path
    hit = _API_CACHE.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    req = urllib.request.Request(key, headers={"Accept": "application/json", "User-Agent": "ipob-quality-gate/1.0",
                                               **({"X-API-Key": os.getenv("IPOB_API_KEY")} if os.getenv("IPOB_API_KEY") else {})})
    with urllib.request.urlopen(req, timeout=8) as r:
        data = json.loads(r.read().decode("utf-8"))
    _API_CACHE[key] = (time.time(), data)
    return data


def _norm(s: str) -> str:
    s = re.sub(r"\b(limited|ltd|ipo|india|private|pvt|the|sme|nse|bse|emerge)\b", " ", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def match_ipo(title: str, entity: str, ipos: Iterable[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    want = _norm(entity or "") or _norm(title.split(":")[0])
    if not want:
        return None
    best, best_score = None, 0.0
    for ipo in ipos:
        name = _norm(ipo.get("ipo_name", ""))
        if not name:
            continue
        score = difflib.SequenceMatcher(None, want, name).ratio()
        if name in want or want in name:
            score = max(score, 0.95)
        if score > best_score:
            best, best_score = ipo, score
    return best if best_score >= 0.85 else None


def _nums(s: str) -> List[float]:
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s)]


def check_facts(title: str, text: str, entity: str, ipos: Optional[List[Dict[str, Any]]] = None) -> List[str]:
    """Compares price band, lot size and open/close dates with IPO Bulletin's database."""
    issues: List[str] = []
    try:
        if ipos is None:
            data = _api_get("/api/v1/ipos/upcoming")
            ipos = data.get("data", data) if isinstance(data, dict) else data
    except Exception as e:
        print(f"[QUALITY] fact source unavailable ({e}); skipping fact check")
        return issues
    ipo = match_ipo(title, entity, ipos or [])
    if not ipo:
        return issues
    name = ipo.get("ipo_name", "the IPO")
    lo, hi = ipo.get("price_band_low"), ipo.get("price_band_high")
    # price band: "₹123–₹130", "Rs 123-130", "123 to 130 per share"
    for m in re.finditer(r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(?:–|-|to)\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)", text, re.I):
        a, b = float(m.group(1).replace(",", "")), float(m.group(2).replace(",", ""))
        if lo and hi and a < b and (a > 20 or b > 20) and abs(b - a) / max(b, 1) < 0.35:
            if abs(a - float(lo)) > 0.51 or abs(b - float(hi)) > 0.51:
                issues.append(f"price band ₹{a:g}-₹{b:g} in article but database has ₹{float(lo):g}-₹{float(hi):g} for {name}")
            break
    lot = ipo.get("lot_size")
    m = re.search(r"lot (?:size )?of\s*([\d,]+)\s*shares|([\d,]+)\s*shares per lot|minimum (?:bid|lot) of\s*([\d,]+)", text, re.I)
    if lot and m:
        val = int(next(g for g in m.groups() if g).replace(",", ""))
        if val != int(lot):
            issues.append(f"lot size {val} in article but database has {lot} for {name}")
    today = _dt.datetime.now(IST).date()
    for field_, words in (("open_date", r"opens?|opening"), ("close_date", r"closes?|closing")):
        v = ipo.get(field_)
        if not v:
            continue
        try:
            dbd = _dt.date.fromisoformat(str(v)[:10])
        except Exception:
            continue
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if re.search(rf"\b(?:{words})\b", sent, re.I) and re.search(r"subscription|ipo|issue|bidding", sent, re.I):
                ds = [d for d, _ in find_dates(sent)]
                if ds and dbd not in ds and all(abs((d - dbd).days) <= 20 for d in ds) and abs((ds[0] - today).days) < 60:
                    issues.append(f"{field_.replace('_', ' ')} {ds[0].isoformat()} in article but database has {dbd.isoformat()} for {name}")
                break
    return issues


def recent_titles_from_db(limit: int = 300) -> List[str]:
    try:
        import sqlite3
        con = sqlite3.connect(DATA_DIR / "published.db")
        rows = con.execute("SELECT title FROM published_articles ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        con.close()
        return [r[0] for r in rows if r and r[0]]
    except Exception:
        return []


def recent_titles_from_site(hours: int = 48, limit: int = 60) -> List[str]:
    """Titles published on the live site in the last `hours` (public REST, no auth).
    Covers posts made by any runner (PC or GitHub), which the local DB may not know about."""
    try:
        import urllib.request
        base = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
        after = (_dt.datetime.utcnow() - _dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
        url = f"{base}/wp-json/wp/v2/posts?per_page={limit}&after={after}&_fields=title"
        req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-QualityGate/2"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        import html as _html
        return [_html.unescape(re.sub(r"<[^>]+>", "", d.get("title", {}).get("rendered", ""))) for d in data]
    except Exception:
        return []


def _similarity(a: str, b: str) -> float:
    """0..1 similarity robust to reordered or reworded endings (rapidfuzz if installed)."""
    try:
        from rapidfuzz import fuzz
        return max(fuzz.token_set_ratio(a, b), fuzz.ratio(a, b)) / 100.0
    except Exception:
        ta, tb = set(a.split()), set(b.split())
        jac = len(ta & tb) / max(1, len(ta | tb))
        return max(difflib.SequenceMatcher(None, a, b).ratio(), jac)


def _stem(title: str) -> str:
    """Headline before the first ':' / ' - ' / '|' (the story itself, without the angle)."""
    return _norm(re.split(r"\s*(?::|\s[-\u2013\u2014|]\s)", title, maxsplit=1)[0])


def near_duplicate(title: str, recent: Iterable[str], threshold: float = 0.88) -> Optional[str]:
    t, ts = _norm(title), _stem(title)
    for r in recent:
        if not r:
            continue
        rn, rs = _norm(r), _stem(r)
        if difflib.SequenceMatcher(None, t, rn).ratio() >= threshold:
            return r
        if _similarity(t, rn) >= float(os.getenv("DUP_FUZZY_THRESHOLD", "0.85")):
            return r
        # same story stem ("India IPO market surpasses $9B in Q3") with a different angle after the colon
        if len(ts.split()) >= 3 and _similarity(ts, rs) >= 0.88:
            return r
        if len(ts.split()) >= 2 and ts == rs:
            return r
        # Evergreen / educational topic similarity (e.g. Anchor Investor norms/lock-in, Grey Market / Kostak / Sauda)
        t_tokens = set(re.findall(r"[a-z0-9]+", t))
        r_tokens = set(re.findall(r"[a-z0-9]+", rn))
        if {"anchor", "investor"} <= t_tokens and {"anchor", "investor"} <= r_tokens and any(k in t_tokens and k in r_tokens for k in ("lock", "norms", "volatility", "expiry", "allocation")):
            return r
        if {"grey", "market"} <= t_tokens and {"grey", "market"} <= r_tokens and any(k in t_tokens or k in r_tokens for k in ("kostak", "sauda", "premium")):
            return r
    return None


def check_same_entity_similarity_90d(title: str, entity: str = "", pool: Optional[List[str]] = None,
                                     threshold: float = 0.65, exclude_title: str = "") -> Optional[str]:
    """Checks if a post with >threshold similarity (default 0.65) on the same company/topic exists
    in the last 90 days. Compares against published articles as well as drafts and retired posts.
    Logs every block with the matched post ID."""
    rows: List[str] = []
    id_map: Dict[str, Optional[int]] = {}

    try:
        import sqlite3
        con = sqlite3.connect(DATA_DIR / "published.db")
        cutoff = (_dt.datetime.now(IST) - _dt.timedelta(days=90)).isoformat()
        cur = con.cursor()
        # Query published articles with post ID
        cur.execute("SELECT wp_post_id, title FROM published_articles WHERE published_at >= ? ORDER BY id DESC", (cutoff,))
        for post_id, t in cur.fetchall():
            if t:
                rows.append(t)
                id_map[t] = post_id
        con.close()
    except Exception:
        pass

    # Include drafts and retired posts (from retired_posts.json or duplicate_merges)
    try:
        retire_file = DATA_DIR / "retired_posts.json"
        if retire_file.exists():
            with open(retire_file, "r", encoding="utf-8") as rf:
                rdata = json.load(rf)
                for item in rdata:
                    t = item.get("title")
                    pid = item.get("id") or item.get("post_id")
                    if t and t not in id_map:
                        rows.append(t)
                        id_map[t] = pid
    except Exception:
        pass

    try:
        merge_file = DATA_DIR / "duplicate_merges_phase3.json"
        if merge_file.exists():
            with open(merge_file, "r", encoding="utf-8") as mf:
                mdata = json.load(mf)
                for pair in mdata.get("pairs", []):
                    dt = pair.get("draft_title")
                    did = pair.get("draft_id")
                    if dt and dt not in id_map:
                        rows.append(dt)
                        id_map[dt] = did
    except Exception:
        pass

    if pool:
        seen = set(rows)
        for p in pool:
            if p and p not in seen:
                rows.append(p)
                seen.add(p)

    if not rows:
        return None

    from content.dedup import is_entity_match, extract_entity_from_title
    target_entity = (entity or extract_entity_from_title(title) or "").strip().lower()
    if not target_entity or len(target_entity) < 3:
        return None

    t_norm = _norm(title)
    ex_norm = _norm(exclude_title) if exclude_title else ""
    for r in rows:
        if ex_norm and _norm(r) == ex_norm:
            continue
        r_entity = extract_entity_from_title(r)
        if r_entity and is_entity_match(target_entity, r_entity):
            sim = _similarity(t_norm, _norm(r))
            if sim >= threshold:
                matched_id = id_map.get(r)
                id_str = f"post #{matched_id} " if matched_id else ""
                print(f"[UNIQUENESS-GATE] Blocked '{title}': similarity {sim:.2f} >= {threshold:.2f} to {id_str}('{r}')")
                return f"{id_str}'{r}' (similarity {sim:.2f})"
    return None



def readability_note(text: str) -> Optional[str]:
    """Flesch reading ease via textstat (if installed). Informational only."""
    try:
        import textstat
        score = textstat.flesch_reading_ease(text[:20000])
        if score < 20:
            return f"hard to read (Flesch {score:.0f}); shorten sentences"
    except Exception:
        pass
    return None



# --------------------------------------------------------------------------------------
# Main entry
# --------------------------------------------------------------------------------------
def review_article(title: str, content_html: str, item: Optional[Dict[str, Any]] = None,
                   dossier: Optional[Dict[str, Any]] = None, category: str = "",
                   now: Optional[_dt.datetime] = None, ipos: Optional[List[Dict[str, Any]]] = None,
                   recent_titles: Optional[List[str]] = None) -> GateResult:
    if os.getenv("QUALITY_GATE", "on").lower() in ("off", "0", "false", "no"):
        return GateResult("publish", content_html)
    item = item or {}
    dossier = dossier or {}
    now = now or _dt.datetime.now(IST)

    html, fixes = auto_fix(content_html)
    text = re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" ", strip=True)) if BeautifulSoup else re.sub(r"<[^>]+>", " ", html)
    res = GateResult("publish", html, title=title, fixes=fixes)

    # blocks
    from quality.publish_rules import check_generation_failure
    gen_ok, gen_reason = check_generation_failure(title, html)
    if not gen_ok:
        res.blocks.append(f"generation failure / non-financial refusal: {gen_reason}")

    # SEBI regulatory compliance & numeric factuality gate (Q6)
    from quality.sebi_quality_gate import verify_sebi_rules
    sebi_ok, sebi_reason, sebi_rule = verify_sebi_rules(title, html, category=category, metadata=item)
    if not sebi_ok:
        res.blocks.append(sebi_reason)

    # Check unclosed tags and abrupt end of content
    open_tables = html.lower().count("<table")
    close_tables = html.lower().count("</table")
    if open_tables != close_tables:
        res.blocks.append(f"unclosed table tag in article content ({open_tables} open, {close_tables} close)")

    clean_body = re.sub(r'<script.*?</script>', '', html, flags=re.DOTALL | re.I)
    clean_body = re.sub(r'<style.*?</style>', '', clean_body, flags=re.DOTALL | re.I)
    clean_body = re.sub(r'<[^>]+>', ' ', clean_body).strip()
    if clean_body:
        last_word = clean_body.split()[-1]
        if not any(clean_body.endswith(p) for p in ('.', '!', '?', ':', '"', "'", '—', '…', ']', ')', '}')) and len(last_word) > 1:
            res.blocks.append(f"abrupt end of content: article text cuts off without terminal punctuation (ends with '{last_word}')")

    if len(text.split()) < 250:
        res.blocks.append(f"article only {len(text.split())} words after clean-up")

    from quality.publish_rules import validate_title, repair_title
    t_ok, t_errs = validate_title(title, category=category, entity=dossier.get("entity") or item.get("company") or "")
    if not t_ok:
        repaired = repair_title(title, category=category, entity=dossier.get("entity") or item.get("company") or "")
        r_ok, r_errs = validate_title(repaired, category=category, entity=dossier.get("entity") or item.get("company") or "")
        if r_ok:
            res.fixes.append(f"auto-repaired title format: '{title}' -> '{repaired}'")
            title = repaired
            res.title = repaired
        else:
            res.blocks.append(f"invalid title format: {'; '.join(t_errs)}")

    # SEO element length & plain-English jargon check
    try:
        from quality.seo_element_gate import validate_title_seo, repair_title_seo, audit_readability
        seo_ok, seo_issues = validate_title_seo(title)
        if not seo_ok:
            repaired_seo = repair_title_seo(title)
            if repaired_seo != title:
                res.fixes.append(f"simplified title SEO/jargon: '{title}' -> '{repaired_seo}'")
                title = repaired_seo
                res.title = repaired_seo
            else:
                res.fixes.append("title length note: " + "; ".join(seo_issues))
        read_stats = audit_readability(text)
        for r_iss in read_stats.get("issues", []):
            res.fixes.append("readability note: " + r_iss)
    except Exception as e:
        res.fixes.append(f"seo gate error: {e}")

    pool = list(recent_titles) if recent_titles is not None else (recent_titles_from_db() + recent_titles_from_site())
    dup = near_duplicate(title, pool)
    if dup:
        res.blocks.append(f"near-duplicate of recent post '{dup[:70]}'")

    # 90-day entity similarity guard (Uniqueness & Value Gate)
    entity_target = dossier.get("entity") or item.get("company") or ""
    entity_dup = check_same_entity_similarity_90d(title, entity=entity_target, pool=recent_titles)
    if entity_dup:
        res.blocks.append(f"high semantic similarity (>0.65) to post on same entity in last 90 days: '{entity_dup}' - update living post instead")


    # Original element verification (must have comparison table, regulatory filing quote, or what-changed box)
    from quality.publish_rules import has_original_element
    orig_ok, orig_types = has_original_element(html, title=title, category=category)
    if not orig_ok:
        res.issues.append("lacks required original element (must include data table, filing quote, or what-changed analysis)")


    # review issues
    adv = find_advice(text)
    if adv:
        res.issues.append("advice language: " + ", ".join(sorted(set(a.lower() for a in adv))))
    if VERDICT_RE.search(text):
        res.issues.append("verdict wording still present after clean-up")
    junk = find_junk(html)
    if junk:
        res.issues.append("template leftovers: " + ", ".join(junk))
    if not DISCLAIMER_RE.search(text):
        res.issues.append("no 'not investment advice / SEBI' disclaimer")
    res.issues += check_freshness(title, text, item, now)
    res.issues += check_facts(title, text, dossier.get("entity") or item.get("company") or "", ipos)
    note = readability_note(text)
    if note:
        res.fixes.append("note: " + note)   # informational, never blocks

    strict = os.getenv("GATE_STRICT", "off").lower() in ("on", "1", "true", "yes")
    if res.blocks or (strict and res.issues):
        res.status = "reject"
    elif res.issues:
        res.status = "draft"
    _log(title, item, res)
    return res


def _log(title: str, item: Dict[str, Any], res: GateResult) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": _dt.datetime.now(IST).isoformat(timespec="seconds"), "title": title,
                                "source": item.get("source"), "url": item.get("url"), "status": res.status,
                                "fixes": res.fixes, "issues": res.issues, "blocks": res.blocks},
                               ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[QUALITY] could not write log: {e}")
