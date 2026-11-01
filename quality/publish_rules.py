"""
Publishing rules applied after an article is written and before it is published (owner approved, SEO plan
priority 1). Every skip is logged to data/skipped_posts.jsonl with the reason.

1. Same IPO / company within 48 hours (SAME_COMPANY_HOURS): the new article is skipped unless it carries a new
   milestone fact the earlier coverage did not: GMP change, subscription status, price band / dates,
   allotment, listing result (content/fact_signals.py).
2. Primary source: an IPO article must link to at least one primary source (NSE / BSE issue page, RHP / DRHP,
   SEBI). A primary link found in the source story or research dossier is added as a "Primary source" line;
   otherwise the article is skipped (PRIMARY_SOURCE_RULE=skip, default) or saved as a draft (=draft).
   Links are never invented.

3. Cap-exempt breaking news (only once the daily cap is reached; content/publish_pace.py): an IPO article whose
   new facts include a hard fact (HARD_FACTS: allotment out, listing result, final subscription figures, price
   band announced) may use one of the CAP_EXEMPT_PER_DAY extra slots.

The daily cap, window and spacing (DAILY_POST_CAP, 07:00-23:00 IST) live in content/publish_pace.py.
"""
from __future__ import annotations

import datetime as _dt
import html as _html
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from content import fact_signals as fs

ROOT = Path(__file__).resolve().parent.parent
SKIP_LOG = ROOT / "data" / "skipped_posts.jsonl"
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
PRIMARY_HOSTS = ("nseindia.com", "bseindia.com", "sebi.gov.in")
PRIMARY_DOC = re.compile(r"(?:^|[/_\-.])(?:d?rhp|prospectus|offer[-_]?document)(?:[/_\-.]|$)", re.I)
IPO_WORDS = re.compile(r"\b(ipo|drhp|rhp|grey market|gmp|allotment|price band|public issue|sme issue|listing day)\b", re.I)


def same_company_hours() -> int:
    try:
        return max(0, int(os.getenv("SAME_COMPANY_HOURS") or 48))
    except ValueError:
        return 48


def log_skip(title: str, reason: str, entity: str = "", details: Optional[Dict[str, Any]] = None,
             source_url: str = "") -> None:
    """One JSON line per skipped article (data/skipped_posts.jsonl, committed by the publish workflow)."""
    try:
        SKIP_LOG.parent.mkdir(parents=True, exist_ok=True)
        with SKIP_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": _dt.datetime.now(IST).isoformat(timespec="seconds"), "title": title,
                                "entity": entity, "reason": reason, "details": details or {},
                                "source_url": source_url}, ensure_ascii=False, default=sorted) + "\n")
    except Exception as e:
        print(f"[SKIP-LOG] could not write: {type(e).__name__}")
    print(f"[SKIPPED] {title[:70]} - {reason}")
    try:
        from content import run_outcome
        run_outcome.note_skip(reason)
    except Exception:
        pass


# ---- Off-mission topic guard (>= 70% IPO / Primary market focus) ----------------------------------------------
OFF_MISSION_PATTERNS = [
    re.compile(r"\b(?:european equities|stoxx\s*600|ftse\s*100|dax\s*40|cac\s*40)\b", re.I),
    re.compile(r"\b(?:nicholas sleep|warren buffett philosophy|munger wisdom|investor biography)\b", re.I),
    re.compile(r"\b(?:wall street opening bell|s&p 500 closes|dow jones falls)\b", re.I),
]


def check_off_mission_topic(title: str, summary: str = "") -> Tuple[bool, str]:
    """Blocks off-mission topics that dilute IPO authority (e.g. European equities, generic US macro, investor biographies)."""
    comb = f"{title} {summary}"
    for pat in OFF_MISSION_PATTERNS:
        if pat.search(comb):
            return False, f"off-mission topic blocked: matches '{pat.pattern}'"
    return True, ""


# ---- Generation failure & AI refusal hard gate ----------------------------------------------------------------
GENERATION_FAILURE_PATTERNS = [
    re.compile(r"Article Generation Skipped", re.I),
    re.compile(r"Non-Financial Topic", re.I),
    re.compile(r"\bI cannot\b", re.I),
    re.compile(r"\bI am unable\b", re.I),
    re.compile(r"\bAs an AI\b", re.I),
    re.compile(r"\bas a language model\b", re.I),
    re.compile(r"\bprovided topic\b", re.I),
    re.compile(r"\binsufficient data\b", re.I),
    re.compile(r"Generation Skipped", re.I),
    re.compile(r"\bcannot generate an article\b", re.I),
    re.compile(r"\bnot a financial topic\b", re.I),
    re.compile(r"\bdeclined to generate\b", re.I),
    re.compile(r"\bunable to produce an article\b", re.I),
    re.compile(r"\bI apologize, but\b", re.I),
]

FINANCIAL_RELEVANCE_WORDS = re.compile(
    r"\b(ipo|drhp|rhp|sebi|nse|bse|allotment|price band|issue|shares|equity|valuation|gmp|grey market|listing|investor|investors|subscription|subscribed|anchor|promoter|market cap|bidding|lot size|crore|retail|nii|qib|nifty|sensex)\b",
    re.I
)

MIN_ARTICLE_WORDS = 300
MIN_ARTICLE_CHARS = 1500
MIN_FINANCIAL_CONCEPTS = 3


def check_generation_failure(title: str, content_html: str) -> Tuple[bool, str]:
    """Hard gate blocking drafts containing generation-failure phrases, refusal text,
    insufficient length, or low IPO/financial relevance.
    """
    comb = f"{title}\n{content_html}"
    for pat in GENERATION_FAILURE_PATTERNS:
        match = pat.search(comb)
        if match:
            return False, f"generation-failure phrase detected: '{match.group(0)}'"

    # Extract plain text
    text = re.sub(r"<[^>]+>", " ", content_html or "")
    text = re.sub(r"\s+", " ", text).strip()
    words = text.split()

    if len(words) < MIN_ARTICLE_WORDS or len(text) < MIN_ARTICLE_CHARS:
        return False, f"insufficient length ({len(words)} words, {len(text)} chars; minimum is {MIN_ARTICLE_WORDS} words / {MIN_ARTICLE_CHARS} chars)"

    # Financial / IPO relevance score
    found_concepts = set(m.group(0).lower() for m in FINANCIAL_RELEVANCE_WORDS.finditer(f"{title} {text}"))
    if len(found_concepts) < MIN_FINANCIAL_CONCEPTS:
        return False, f"insufficient financial/IPO relevance score ({len(found_concepts)} concepts found; minimum is {MIN_FINANCIAL_CONCEPTS})"

    return True, ""


# ---- 1. same company within 48 h ------------------------------------------------------------------------------
_RECENT: Dict[str, List[Dict]] = {}


def recent_site_posts(hours: int, get=None) -> List[Dict]:
    """Posts published in the last `hours` (public REST; title, content, link). Cached per run."""
    key = str(hours)
    if key in _RECENT:
        return _RECENT[key]
    base = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
    after = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
    url = f"{base}/wp-json/wp/v2/posts?" + urllib.parse.urlencode(
        {"after": after, "per_page": 100, "_fields": "id,title,content,link,date"})
    try:
        if get:
            data = get(url)
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-PublishRules/1"})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"[RULES] recent posts unavailable ({type(e).__name__}); falling back to local published.db")
        data = []
    if not data:
        try:
            import sqlite3
            from content.publish_pace import DB
            if DB.exists():
                con = sqlite3.connect(str(DB))
                rows = con.execute(
                    "SELECT id, title FROM published_articles WHERE published_at >= datetime('now', ?) ORDER BY id DESC LIMIT 50",
                    (f"-{hours} hours",)
                ).fetchall()
                con.close()
                data = [{"id": r[0], "title": {"rendered": r[1]}, "content": {"rendered": r[1]}} for r in rows if r[1]]
        except Exception:
            pass
    out = [{"id": d.get("id"), "link": d.get("link"),
            "title": _html.unescape(re.sub(r"<[^>]+>", "", (d.get("title") or {}).get("rendered", ""))),
            "content": (d.get("content") or {}).get("rendered", "")} for d in data or []]
    _RECENT[key] = out
    return out


def same_company_posts(entity: str, title: str, recent: Iterable[Dict]) -> List[Dict]:
    from content.dedup import extract_entity_from_title, is_entity_match
    want = (entity or extract_entity_from_title(title) or "").strip()
    if not want:
        return []
    return [p for p in recent if is_entity_match(want, extract_entity_from_title(p.get("title", "")))]


def check_same_company(title: str, content_html: str, entity: str, recent: Iterable[Dict]) -> Tuple[bool, str, Dict]:
    """(allowed, reason, details). Allowed when no post on the company in the window, or the article adds a fact."""
    if same_company_hours() == 0:                      # only an explicit SAME_COMPANY_HOURS=0 turns the rule off
        return True, "", {}
    earlier = same_company_posts(entity, title, recent)
    if not earlier:
        return True, "", {}
    seen = fs.merge(*(fs.facts(p.get("title", "") + " " + p.get("content", "")) for p in earlier))
    new = fs.new_facts(fs.facts(title + " " + content_html), seen)
    ids = [p.get("id") for p in earlier]
    if new:
        return True, "new fact: " + ", ".join(sorted(new)), {"earlier_posts": ids, "new_facts": sorted(new)}
    return False, (f"same company already covered in the last {same_company_hours()} h "
                   f"(post {', '.join(str(i) for i in ids)}) and no new GMP / subscription / price band / dates / "
                   "allotment / listing fact"), {"earlier_posts": ids}


# ---- 1b. already listed companies guard (work order A) ---------------------------------------------------------
# Decided by the official exchange register (research/listed_register.py: NSE main + SME, BSE equity + SME, with
# listing dates). This hand-typed list is only an extra safety net for long-listed names (no listing date).
ALREADY_LISTED_ENTITIES = {
    "ntpc green energy", "afcons infrastructure", "waaree energies", "ather energy", "swiggy",
    "acme solar holdings", "hyundai motor india", "bajaj housing finance", "premier energies",
    "krn heat exchanger", "western carriers", "ola electric mobility", "brainbees solutions", "firstcry",
    "diffusion engineers", "manba finance", "northern arc capital", "arkade developers", "kross",
    "tolins tyres", "gala precision engineering", "orient technologies", "saraswati saree depot",
    "unicommerce esolutions", "ceigall", "akums drugs and pharmaceuticals", "tata technologies",
    "mankind pharma", "jio financial services", "ireda", "zomato", "eternal", "paytm", "one 97 communications",
    "life insurance corporation", "hdb financial services", "hexaware technologies", "nsdl",
    "national securities depository",
}
LISTING_WINDOW_DAYS = 7
# An article that presents the company as a coming / open IPO
# ("opens" as in an issue opening; "Tata Motors opens 2% higher" is market news, not an IPO claim)
IPO_CLAIM_RE = re.compile(r"\b(ipo|drhp|rhp|upcoming|price band|public issue|files? (?:for|draft)|opens?\b(?!\s+(?:\d|higher|lower|flat|"
                          r"up\b|down\b|gap|in the (?:green|red)|positive|negative|strong|weak)))", re.I)
LISTING_DAY_RE = re.compile(r"\b(debut\w*|listing[- ]day|listing gains?|lists? at|listed at|shares list)\b", re.I)


def _register_match(name: str, reg: Optional[Dict] = None) -> Optional[Dict]:
    from research import listed_register as L
    hit = L.lookup(name, reg)
    n = L.norm(name)
    known = bool(n) and any(n == L.norm(x) or (len(n) >= 5 and L.norm(x).startswith(n + " ")) for x in ALREADY_LISTED_ENTITIES)
    if hit:
        return {**hit, "known_listed": True} if known and not hit.get("date") else hit
    if known:
        return {"name": name, "symbol": "", "exchange": "NSE/BSE", "date": None, "exact_date": False, "known_listed": True}
    return None


def check_not_already_listed(title: str, content_html: str = "", entity: str = "", category: str = "",
                             today: Optional[_dt.date] = None, reg: Optional[Dict] = None,
                             unknown_date_blocks: bool = True) -> Tuple[bool, str]:
    """(ok, reason). Blocks an IPO / DRHP / "upcoming" / "price band" / "opens" story (or anything filed under IPO
    News & Analysis) about a company the register lists more than 7 days ago, and a listing-day story outside the
    7 days after the real listing date. Used before generating and again before publishing."""
    from content.dedup import extract_entity_from_title
    today = today or _dt.datetime.now(IST).date()
    names = [n for n in ((entity or "").strip(), (extract_entity_from_title(title or "") or "").strip()) if n]
    hit = next((h for h in (_register_match(n, reg) for n in names) if h), None)
    if not hit:
        return True, ""
    listed = _dt.date.fromisoformat(hit["date"]) if hit.get("date") else None
    if listed is None and not unknown_date_blocks and not hit.get("known_listed"):
        return True, ""                       # audit of an older post: can't show it was listed before the post
    when = f"on {listed:%d %b %Y}" if listed else "(listing date not in the register)"
    days = (today - listed).days if listed else None
    label = f"'{hit['name']}' is listed on {hit['exchange']} {when}"
    if LISTING_DAY_RE.search(title or ""):
        if days is not None and days <= LISTING_WINDOW_DAYS:   # before listing (allotment, expected gains) or within 7 days
            return True, ""
        return False, f"{label}; listing-day stories only run in the {LISTING_WINDOW_DAYS} days after listing"
    if category == "IPO News & Analysis" or IPO_CLAIM_RE.search(title or ""):
        if days is not None and days <= LISTING_WINDOW_DAYS:
            return True, ""                                     # just listed: IPO follow-ups still current
        return False, f"{label}; cannot publish it as an upcoming IPO / DRHP story (already listed)"
    return True, ""


# ---- 2. primary source ------------------------------------------------------------------------------------------
def is_ipo_article(title: str, category: str = "", content_html: str = "") -> bool:
    return bool(IPO_WORDS.search(title or "") or re.search(r"\bipo\b", category or "", re.I))


def is_primary_url(url: str) -> bool:
    try:
        parts = urllib.parse.urlsplit(url or "")
    except ValueError:
        return False
    if parts.scheme not in ("http", "https"):
        return False
    host = (parts.hostname or "").lower()
    if any(host == h or host.endswith("." + h) for h in PRIMARY_HOSTS):
        return True
    return parts.path.lower().endswith(".pdf") and bool(PRIMARY_DOC.search(parts.path))


def primary_links(content_html: str) -> List[str]:
    return [u for u in (_html.unescape(m) for m in re.findall(r'href=["\']([^"\']+)["\']', content_html or ""))
            if is_primary_url(u)]


def _candidate_urls(item: Dict, dossier: Dict) -> List[str]:
    urls = [item.get("url", "")] + list(item.get("links") or []) + list(dossier.get("source_urls") or [])
    for snip in dossier.get("ground_truth_snippets") or []:
        urls += re.findall(r"https?://[^\s\"'<>)]+", str(snip))
    seen, out = set(), []
    for u in urls:
        u = (u or "").rstrip(".,;")
        if u and u not in seen and is_primary_url(u):
            seen.add(u)
            out.append(u)
    return out


# Official NSE / BSE issue pages from the exchange feed the IPO calendar already uses
# (research/ipo_calendar_updater.get_exchange_data: urls.nse / urls.bse per issue). Cached per run and in
# data/exchange_links.json (last good copy, used when the feed is down).
EXCHANGE_LINKS_FILE = ROOT / "data" / "exchange_links.json"
_EXCHANGE: Dict[str, Dict[str, str]] = {}
_NAME_NOISE = re.compile(r"\b(limited|ltd|ipo|sme|private|pvt|the|india|industries|company|co)\b")


def name_key(name: str) -> str:
    name = _html.unescape(name or "").lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]", "", _NAME_NOISE.sub(" ", name))


def exchange_links(fetch=None) -> Dict[str, Dict[str, str]]:
    """{name key: {"name", "nse", "bse"}} for issues with an official exchange URL."""
    if _EXCHANGE:
        return _EXCHANGE
    ipos = []
    try:
        if fetch is None:
            from research.ipo_calendar_updater import get_exchange_data as fetch
        ipos = fetch() or []
    except Exception as e:
        print(f"[RULES] exchange feed unavailable ({type(e).__name__})")
    out = {}
    for i in ipos:
        urls = i.get("urls") or {}
        links = {k: urls.get(k) for k in ("nse", "bse") if urls.get(k) and is_primary_url(urls.get(k))}
        key = name_key(i.get("companyName", ""))
        if links and len(key) >= 4:
            dates = [i.get(k) for k in ("issueStartDate", "issueEndDate", "listingDate") if i.get(k)]
            out[key] = {"name": i.get("companyName", ""), **links, "dates": dates}
    if out:
        try:
            EXCHANGE_LINKS_FILE.parent.mkdir(parents=True, exist_ok=True)
            EXCHANGE_LINKS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
        except OSError:
            pass
    else:
        try:
            out = json.loads(EXCHANGE_LINKS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out = {}
    _EXCHANGE.update(out)
    return _EXCHANGE


def exchange_link_for(entity: str, title: str = "", links: Optional[Dict] = None) -> Optional[Tuple[str, str]]:
    """(url, "NSE"/"BSE") of the issue page for the company, matched on the normalised name."""
    links = exchange_links() if links is None else links
    from content.dedup import extract_entity_from_title
    for cand in (entity, extract_entity_from_title(title or "")):
        k = name_key(cand)
        if len(k) < 4:
            continue
        hit = links.get(k) or next((v for key, v in links.items()
                                    if len(key) >= 6 and (key.startswith(k) or k.startswith(key))), None)
        if hit:
            if hit.get("nse"):
                return hit["nse"], "NSE"
            if hit.get("bse"):
                return hit["bse"], "BSE"
    return None


def _source_line(url: str, label: str) -> str:
    return (f'<p class="ipob-primary-source"><small>Primary source: <a href="{_html.escape(url, quote=True)}" '
            f'rel="nofollow noopener" target="_blank">{label} issue page</a></small></p>'
            if label in ("NSE", "BSE") else
            f'<p class="ipob-primary-source"><small>Primary source: <a href="{_html.escape(url, quote=True)}" '
            f'rel="nofollow noopener" target="_blank">{label}</a></small></p>')


def ensure_primary_source(title: str, content_html: str, category: str = "", item: Optional[Dict] = None,
                          dossier: Optional[Dict] = None, entity: str = "",
                          links: Optional[Dict] = None) -> Tuple[str, bool, str]:
    """(html, ok, note). Adds a verified primary link when the article has none: first from the source story /
    dossier, then the official NSE / BSE issue page from the exchange feed. Never invents a link."""
    if not is_ipo_article(title, category, content_html):
        return content_html, True, "not an IPO article"
    if primary_links(content_html):
        return content_html, True, "has primary-source link"
    found = _candidate_urls(item or {}, dossier or {})
    if found:
        u = found[0]
        host = urllib.parse.urlsplit(u).hostname or ""
        label = {"nseindia.com": "NSE", "bseindia.com": "BSE", "sebi.gov.in": "SEBI"}.get(
            next((h for h in PRIMARY_HOSTS if host.endswith(h)), ""), "Offer document")
        return content_html + "\n" + _source_line(u, label), True, f"added primary-source link ({label})"
    hit = exchange_link_for(entity or (item or {}).get("company", ""), title, links)
    if hit:
        return content_html + "\n" + _source_line(*hit), True, f"added primary-source link ({hit[1]} issue page)"
    return content_html, False, "no primary-source link (NSE / BSE issue page, RHP / DRHP or SEBI)"


def primary_source_rule() -> str:
    v = (os.getenv("PRIMARY_SOURCE_RULE") or "skip").lower()
    return v if v in ("skip", "draft", "off") else "skip"


# ---- 3. cap-exempt breaking news ----------------------------------------------------------------------------
HARD_FACTS = ("allotment", "listing", "subscription", "price_band")
HARD_NEWS_WORDS = re.compile(r"\b(allot\w*|list(?:s|ed|ing)|debut\w*|subscri\w*|price band)\b", re.I)


def looks_like_hard_news(item: Dict) -> bool:
    """Cheap pre-check before generating anything: an IPO story whose headline / summary names a hard fact."""
    text = f"{item.get('title') or ''} {item.get('summary') or ''}"
    return is_ipo_article(text) and bool(HARD_NEWS_WORDS.search(text))


def hard_new_facts(title: str, content_html: str, entity: str, recent: Iterable[Dict], category: str = "") -> List[str]:
    """Hard-fact categories in the article that the last 48 h of coverage on the same company did not have."""
    if not is_ipo_article(title, category):
        return []
    earlier = same_company_posts(entity, title, recent)
    seen = fs.merge(*(fs.facts(p.get("title", "") + " " + p.get("content", "")) for p in earlier))
    new = fs.new_facts(fs.facts(title + " " + content_html), seen)
    return sorted(c for c in new if c in HARD_FACTS)


# ---- 4. date grounding (work order A4) ----------------------------------------------------------------------
def feed_dates_for(entity: str, title: str = "", links: Optional[Dict] = None) -> List[str]:
    """Open / close / listing dates of the company's issue in the exchange feed (ISO strings)."""
    links = exchange_links() if links is None else links
    from content.dedup import extract_entity_from_title
    for cand in (entity, extract_entity_from_title(title or "")):
        k = name_key(cand)
        if len(k) < 4:
            continue
        hit = links.get(k) or next((v for key, v in links.items()
                                    if len(key) >= 6 and (key.startswith(k) or k.startswith(key))), None)
        if hit:
            return list(hit.get("dates") or [])
    return []


def check_dates_grounded(title: str, content_html: str, category: str = "", item: Optional[Dict] = None,
                         dossier: Optional[Dict] = None, entity: str = "",
                         links: Optional[Dict] = None) -> Tuple[bool, str]:
    """(ok, reason). Every IPO date in an IPO article must appear in the dossier / source story or exchange feed."""
    if os.getenv("DATE_GROUNDING", "hold").lower() == "off" or not is_ipo_article(title, category, content_html):
        return True, ""
    from content.date_grounding import ungrounded
    item, dossier = item or {}, dossier or {}
    sources = [item.get("title", ""), item.get("summary", ""), dossier.get("original_title", "")]
    sources += [str(s) for s in dossier.get("ground_truth_snippets") or []]
    # Fall back to confirmed dates from dossier (work order N40)
    for k in ("dates", "confirmed_dates", "timeline", "ipo_dates"):
        v = dossier.get(k)
        if isinstance(v, (list, tuple)):
            sources.extend(str(x) for x in v)
        elif isinstance(v, dict):
            sources.extend(f"{dk}: {dv}" for dk, dv in v.items())
    if item.get("source") == "IPO Bulletin Research Bureau" or dossier.get("source") == "IPO Bulletin Research Bureau":
        # Evergreen explainers (no single issue) date themselves "as of" today; that is not an IPO date claim.
        today_ist = _dt.datetime.now(IST)
        sources.append(today_ist.date().isoformat())
        sources.append(today_ist.strftime("%d %b %Y"))
        sources.append(today_ist.strftime("%d %B %Y"))
        sources.append(today_ist.strftime("%B %d, %Y"))
    missing = ungrounded(content_html, sources, feed_dates_for(entity or item.get("company", ""), title, links))
    if missing:
        return False, ("IPO date(s) not found in the source dossier or exchange feed: " + ", ".join(missing)
                       + " (held as draft for review)")
    return True, ""


# ---- 5. title validation (broken / keyword-stuffed titles guard) -----------------------------------
DANGLING_CURRENCY_RE = re.compile(r"₹\s*\d+\s*,\s*(?!\d)", re.I)
DANGLING_END_RE = re.compile(r"₹\s*[\d,]*\s*$|[,:–—\-]\s*$", re.I)
TITLE_PLACEHOLDER_RE = re.compile(r"\b(?:undefined|null)\b|\[.*?\]|\{\{.*?\}\}", re.I)
GENERIC_IPO_SUFFIX_RE = re.compile(r",?\s*(?:Issue Size, Dates & DRHP Details|Price Band, Dates, Lot Size & GMP|Issue Dates, Price Band & GMP|Share Price & News:)", re.I)


def validate_title(title: str, category: str = "", entity: str = "") -> Tuple[bool, List[str]]:
    """Validates post title against broken truncation, dangling numbers, placeholders,
    and improper generic suffix injections on evergreen guides / multi-entity posts."""
    reasons = []
    t = (title or "").strip()
    if not t:
        return False, ["empty title"]

    # 1. Dangling currency fragments like '₹1,' or trailing unclosed amounts
    if DANGLING_CURRENCY_RE.search(t):
        reasons.append("dangling currency number followed by comma (e.g. '₹1,')")
    if DANGLING_END_RE.search(t):
        reasons.append("title ends with dangling currency or trailing punctuation")

    # 2. Template placeholders or empty fields (undefined, null, {{}}, [])
    if TITLE_PLACEHOLDER_RE.search(t):
        reasons.append("template placeholder or empty variable in title")

    # 3. Generic IPO suffixes on educational / guide / market overview posts
    cat_lower = (category or "").lower()
    t_lower = t.lower()
    is_guide_or_market = (
        any(k in cat_lower for k in ("guide", "education", "glossary", "tutorial", "feature", "editorial", "market analysis", "opinions"))
        or any(k in t_lower for k in ("how to", "what is", "explained", "explaining", "understanding", "mechanics", "checklist", "difference between", "asba", "kostak", "sauda"))
    )
    if is_guide_or_market and GENERIC_IPO_SUFFIX_RE.search(t):
        reasons.append("generic IPO/stock listing suffix injected on non-IPO or educational post")

    # 4. Multi-company stock headline with 'Share Price & News'
    if re.search(r"(&|and|,|vs).*share price & news", t, re.I):
        reasons.append("'Share Price & News' injected into multi-company comparison headline")

    return (len(reasons) == 0, reasons)


# ---- 6. originality & value anchor check (Uniqueness & Value Gate) --------------------------------
ORIGINAL_TABLE_KEYWORDS = re.compile(
    r"\b(p/e\s*(?:ratio|multiple)?|ev/ebitda|ronw|roce|eps|pat\s*(?:margin|growth)?|ebitda|revenue|"
    r"price band|lot size|issue size|implied listing|allotment (?:ratio|shares|basis)|"
    r"qib\s*(?:quota|portion|bids)|(?:s|b)?nii\s*(?:quota|bids)|retail (?:quota|portion|category)|"
    r"grey market premium|gmp trend)\b",
    re.I
)
REGULATORY_CITATION_RE = re.compile(
    r"(?:<blockquote>[\s\S]{15,}?</blockquote>|draft red herring prospectus|red herring prospectus|\bdrhp\b|\brhp\b|"
    r"sebi (?:observation letter|approval|circular|filing|norms)|section\s+[ivx\d]+|objects of the issue|"
    r"basis for issue price|risk factors (?:section|disclosed|outlined|detailed)|prospectus filed with (?:roc|registrar))",
    re.I
)
WHAT_CHANGED_RE = re.compile(
    r"(?:class=[\"']ipob-(?:what-changed|live-update|analysis-box)[\"']|what changed|key analytical takeaway|delta from previous|analyst note)",
    re.I
)


def has_original_element(content_html: str, title: str = "", category: str = "") -> Tuple[bool, List[str]]:
    """Checks that the article contains at least one verified original element:
    1. A comparison / valuation / KPI data table.
    2. A direct verbatim quote or section citation from SEBI / RHP / DRHP.
    3. A 'What Changed' / analysis callout block.
    """
    elements_found = []
    c = content_html or ""
    
    # Check 1: Table with financial/issue metrics
    if "<table" in c.lower() and ORIGINAL_TABLE_KEYWORDS.search(c):
        elements_found.append("proprietary/calculated data table")
        
    # Check 2: Regulatory/RHP quote or section citation
    if REGULATORY_CITATION_RE.search(c):
        elements_found.append("regulatory/RHP filing citation or quote")
        
    # Check 3: What Changed / analytical delta box
    if WHAT_CHANGED_RE.search(c):
        elements_found.append("analytical delta / what-changed callout")

    return (len(elements_found) > 0, elements_found)


def repair_title(title: str, category: str = "", entity: str = "") -> str:
    """Attempts a safe mechanical repair of fixable title formatting issues
    (e.g., removing dangling currency fragments or trailing delimiters, stripping
    improper generic suffixes from educational guides, or cleaning multi-company prefixes)
    so an otherwise valuable post does not forfeit its publishing slot."""
    t = (title or "").strip()
    if not t:
        return t

    # 1. Remove dangling currency fragments like '₹1, '
    t = DANGLING_CURRENCY_RE.sub("", t).strip()

    # 2. Strip dangling ends (trailing currency symbol or delimiter)
    t = DANGLING_END_RE.sub("", t).strip()

    # 3. Strip generic suffix if injected on an educational or guide post
    cat_lower = (category or "").lower()
    t_lower = t.lower()
    is_guide_or_market = (
        any(k in cat_lower for k in ("guide", "education", "glossary", "tutorial", "feature", "editorial", "market analysis", "opinions"))
        or any(k in t_lower for k in ("how to", "what is", "explained", "explaining", "understanding", "mechanics", "checklist", "difference between", "asba", "kostak", "sauda"))
    )
    if is_guide_or_market and GENERIC_IPO_SUFFIX_RE.search(t):
        t = GENERIC_IPO_SUFFIX_RE.sub("", t).strip()

    # 4. Clean multi-company comparison with Share Price & News
    if re.search(r"(&|and|,|vs).*share price & news", t, re.I):
        t = re.sub(r"\s*Share Price & News:\s*", ": ", t, flags=re.I)

    # Final cleanup of any lingering trailing punctuation
    t = re.sub(r"[,:–—\-]\s*$", "", t).strip()
    return t



# ---- 7. SEBI regulatory compliance & numeric factuality gate (Q6) -----------------------------
def check_sebi_rules(title: str, content_html: str, category: str = "", metadata: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
    """Validates draft text against SEBI ICDR rules table (data/rules_sebi.json).
    Blocks publishing if an unbacked, illegal, or erroneous numeric claim is made."""
    from quality.sebi_quality_gate import verify_sebi_rules
    ok, reason, _ = verify_sebi_rules(title, content_html, category=category, metadata=metadata)
    return ok, reason
