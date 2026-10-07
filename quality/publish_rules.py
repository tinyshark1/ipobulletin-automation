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
        print(f"[RULES] recent posts unavailable ({type(e).__name__}); 48 h rule uses titles only")
        data = []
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
    if os.getenv("FORCE_PUBLISH") == "1" or os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch" or same_company_hours() == 0:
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


# ---- 1b. already listed companies guard ---------------------------------------------------------------------
ALREADY_LISTED_ENTITIES = {
    "ntpc green energy", "ntpc green",
    "afcons infrastructure", "afcons",
    "waaree energies", "waaree",
    "ather energy", "ather",
    "swiggy",
    "acme solar holdings", "acme solar",
    "hyundai motor india", "hyundai",
    "tata capital",
    "bajaj housing finance",
    "premier energies",
    "krn heat exchanger", "krn heat",
    "western carriers",
    "ola electric", "ola electric mobility",
    "brainbees solutions", "firstcry",
    "diffusion engineers",
    "manba finance",
    "northern arc capital", "northern arc",
    "arkade developers", "arkade",
    "kross limited", "kross",
    "tolins tyres",
    "gala precision engineering", "gala precision",
    "orient technologies",
    "saraswati saree depot", "saraswati saree",
    "unicommerce esolutions", "unicommerce",
    "ceigall india", "ceigall",
    "akums drugs and pharmaceuticals", "akums drugs",
    "tata technologies",
    "mankind pharma",
    "jio financial services",
    "ireda",
    "zomato", "paytm", "lic", "life insurance corporation",
}
UPCOMING_CLAIM_WORDS = re.compile(
    r"\b(drhp|rhp|upcoming ipo|public issue|debuts soon|files drhp|ipo opens|ipo open|ipo closes|ipo close|bidding begins|ipo dates)\b",
    re.I
)


def check_not_already_listed(title: str, content_html: str = "", entity: str = "", category: str = "") -> Tuple[bool, str]:
    """Ensures an already-listed company is never published as an upcoming IPO or DRHP filing."""
    ent = (entity or "").strip().lower()
    from content.dedup import extract_entity_from_title
    if not ent:
        ent = (extract_entity_from_title(title) or "").strip().lower()
    
    is_listed_company = any(
        listed in ent or ent == listed
        for listed in ALREADY_LISTED_ENTITIES
    )
    if is_listed_company:
        if category == "IPO News & Analysis" or bool(UPCOMING_CLAIM_WORDS.search(title or "")):
            return False, f"company '{ent}' is already listed on BSE/NSE; cannot publish as upcoming IPO / DRHP"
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
            out[key] = {"name": i.get("companyName", ""), **links}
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
