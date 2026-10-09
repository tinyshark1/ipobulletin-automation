"""
Read-only site review, run from GitHub Actions (site-review.yml), with optional fixes that need --execute:

  topics  Live posts on unverified stories, each with its source links; a post whose sources include no primary
          source (exchange / regulator filing or the company's own site) is marked. With --execute those posts
          are moved to DRAFT (never deleted).
  menu    Every nav-menu link that redirects: its final URL. With --execute the menu item is pointed at it.
  ipo-sources  What each IPO data source (api.ipobulletin.com, the exchange feed, IPOFetch) lists as upcoming / open
          right now, to see why the "Upcoming IPOs" views are empty. Read-only.

Logs IDs, titles and URLs only. Dry run unless --execute.

    python tools/site_review.py topics [--execute]
    python tools/site_review.py menu [--execute]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REGULATORS = ("nseindia.com", "bseindia.com", "sebi.gov.in", "sec.gov", "londonstockexchange.com", "fca.org.uk",
              "nasdaq.com", "nyse.com", "rbi.org.in", "mca.gov.in", "krx.co.kr", "dart.fss.or.kr")
# (label, search terms, pattern a post must match, the company's own domains)
TOPICS: List[Tuple[str, Tuple[str, ...], str, Tuple[str, ...]]] = [
    ("Anthropic IPO ($2T / Nasdaq)", ("Anthropic IPO", "Anthropic Nasdaq", "Anthropic"),
     r"anthropic.{0,80}(ipo|nasdaq|listing|\$\s?2\s?(t|trillion))|(ipo|nasdaq).{0,80}anthropic", ("anthropic.com",)),
    ("OpenAI GPT-6 Cyber / $1.2T", ("GPT-6", "OpenAI GPT-6", "OpenAI 1.2 trillion"),
     r"gpt-?6|openai.{0,80}(1\.2\s?(t|trillion)|cyber)", ("openai.com",)),
    ("SK Hynix Solidigm", ("Solidigm", "SK Hynix Solidigm"), r"solidigm", ("skhynix.com", "solidigm.com")),
    ("Coca-Cola India IPO", ("Coca-Cola India IPO", "Hindustan Coca-Cola IPO", "Coca-Cola IPO"),
     r"coca[- ]?cola.{0,80}(ipo|listing|drhp)", ("coca-colacompany.com", "coca-colaindia.com", "hccb.in")),
    ("Carlsberg India IPO", ("Carlsberg India IPO", "Carlsberg IPO", "Carlsberg"), r"carlsberg.{0,80}(ipo|listing|drhp)",
     ("carlsberggroup.com", "carlsberg.com", "carlsbergindia.com")),
    ("Airtel Money London", ("Airtel Money London", "Airtel Money IPO", "Airtel Money"),
     r"airtel money.{0,120}(london|lse|ipo|listing)", ("airtel.africa", "airtel.in", "airtel.com")),
]


def _wp_request(path: str, body: Optional[Dict] = None):
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    req = urllib.request.Request(f"{WP_URL.rstrip('/')}/wp-json/{path}", method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={**get_auth_header(), "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def _text(v) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", (v or {}).get("rendered", "") if isinstance(v, dict) else str(v or "")))


def links(content_html: str, site_host: str) -> List[str]:
    out = []
    for u in re.findall(r'href=["\']([^"\'#]+)["\']', content_html or ""):
        u = html.unescape(u)
        host = (urllib.parse.urlsplit(u).hostname or "").lower()
        if u.startswith("http") and host and not host.endswith(site_host) and u not in out:
            out.append(u)
    return out


def is_primary(url: str, own: Tuple[str, ...]) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in REGULATORS + own)


def find_topic_posts(get: Callable, site_host: str) -> List[Dict]:
    rows, seen = [], set()
    for label, terms, pattern, own in TOPICS:
        rx = re.compile(pattern, re.I | re.S)
        for term in terms:
            q = urllib.parse.urlencode({"search": term, "status": "publish", "per_page": 50,
                                        "_fields": "id,date,link,title,content"})
            for p in get(f"wp/v2/posts?{q}") or []:
                if p["id"] in seen:
                    continue
                title, body = _text(p.get("title")), (p.get("content") or {}).get("rendered", "")
                if not rx.search(title + " " + _text(body)[:6000]):
                    continue
                seen.add(p["id"])
                src = links(body, site_host)
                rows.append({"topic": label, "id": p["id"], "date": str(p.get("date", ""))[:10], "title": title.strip(),
                             "link": p.get("link", ""), "sources": src,
                             "primary": [u for u in src if is_primary(u, own)]})
    return rows


def topics_report(rows: List[Dict], drafted: List[int], execute: bool) -> str:
    lines = [f"## Unverified-story review ({'executed' if execute else 'dry run'})", "",
             f"{len(rows)} live post(s) found; {sum(1 for r in rows if not r['primary'])} without a primary source "
             f"({'moved to draft' if execute else 'would be moved to draft'}; nothing deleted).", ""]
    for r in rows:
        mark = "OK primary source" if r["primary"] else ("DRAFTED" if r["id"] in drafted else "NO primary source")
        lines.append(f"- **#{r['id']}** {r['date']} [{r['topic']}] {r['title'][:100]} — {mark}")
        lines.append(f"  - URL: {r['link']}")
        for u in r["sources"][:12] or ["(no external source links)"]:
            lines.append(f"  - source: {u}{'  ← primary' if u in r['primary'] else ''}")
    return "\n".join(lines) + "\n"


def final_url(url: str, opener=None, hops: int = 5) -> Tuple[int, str]:
    """(first status, final URL) following up to `hops` redirects with HEAD-like GETs."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = opener or urllib.request.build_opener(NoRedirect)
    first, cur = None, url
    for _ in range(hops):
        try:
            r = opener.open(urllib.request.Request(cur, headers={"User-Agent": "IPOBulletin-site-review"}), timeout=30)
            code, loc = r.status, ""
        except urllib.error.HTTPError as e:
            code, loc = e.code, e.headers.get("Location", "")
        first = first or code
        if code in (301, 302, 303, 307, 308) and loc:
            cur = urllib.parse.urljoin(cur, loc)
            continue
        return first, cur
    return first or 0, cur


def check_urls(paths: List[str], base: str, resolve: Callable = final_url) -> str:
    """Logged-out check of site URLs (no cookies, no auth): first status, where it points, and that page's status."""
    host = (urllib.parse.urlsplit(base).hostname or "").lower()
    path = lambda u: urllib.parse.urlsplit(u).path              # noqa: E731
    lines = ["## URL check (logged out)", "", "| URL | First response | Redirects to | Target status |", "|---|---|---|---|"]
    for raw in paths:
        url = urllib.parse.urljoin(base.rstrip("/") + "/", raw.strip().lstrip("/"))
        if (urllib.parse.urlsplit(url).hostname or "").lower() != host:
            lines.append(f"| {raw.strip()} | skipped: not on this site | | |")
            continue
        first, to = resolve(url, hops=1)
        moved = to != url
        target = resolve(to, hops=1)[0] if moved else ""
        lines.append(f"| {path(url)} | {first} | {path(to) if moved else '-'} | {target} |")
    return "\n".join(lines) + "\n"


def menu_review(get: Callable, resolve: Callable = final_url) -> List[Dict]:
    out = []
    for m in get("wp/v2/menu-items?per_page=100&_fields=id,title,url,menus,type,object") or []:
        url = m.get("url") or ""
        if not url.startswith("http"):
            continue
        code, final = resolve(url)
        if code in (301, 302, 303, 307, 308) and final.rstrip("/") != url.rstrip("/"):
            out.append({"id": m["id"], "title": _text(m.get("title")).strip(), "url": url, "status": code,
                        "final": final, "type": m.get("type")})
    return out


FREE_IPO_SOURCES = [   # (label, warm-up URL or "", URL); all free, read-only
    ("NSE current issues", "https://www.nseindia.com/market-data/all-upcoming-issues-ipo", "https://www.nseindia.com/api/ipo-current-issue"),
    ("NSE upcoming issues", "https://www.nseindia.com/market-data/all-upcoming-issues-ipo", "https://www.nseindia.com/api/all-upcoming-issues?category=ipo"),
    ("BSE public issues", "https://www.bseindia.com/", "https://api.bseindia.com/BseIndiaAPI/api/GetPublicIssue_par_updated/w?flag=1&status=&exchange=&ir_flag=IPO"),
    ("exchange feed (krupashree)", "", "https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json"),
    ("IPOFetch", "", "https://raw.githubusercontent.com/awesome-et/IPOFetch/main/data/ipos.json"),
    ("ipoalerts.in upcoming", "", "https://api.ipoalerts.in/ipos?status=upcoming"),
    ("ipoalerts.in open", "", "https://api.ipoalerts.in/ipos?status=open"),
    ("Chittorgarh mainboard list (HTML)", "", "https://www.chittorgarh.com/report/mainboard-ipo-list-in-india-bse-nse/83/"),
    ("Chittorgarh SME list (HTML)", "", "https://www.chittorgarh.com/report/sme-ipo-list-in-india-bse-nse/84/"),
    ("InvestorGain live GMP (HTML)", "", "https://www.investorgain.com/report/live-ipo-gmp/331/"),
]


def _fetch_text(url: str, warm: str = "") -> Tuple[int, str]:
    import http.cookiejar
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36"
    site = "{0.scheme}://{0.netloc}/".format(urllib.parse.urlsplit(warm or url))
    hdr = {"User-Agent": ua, "Accept": "application/json, text/html, */*", "Accept-Language": "en-IN,en;q=0.9", "Referer": site}
    try:
        if warm:
            op.open(urllib.request.Request(warm, headers=hdr), timeout=25).read()
        with op.open(urllib.request.Request(url, headers=hdr), timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, type(e).__name__


def find_in_sources(names: List[str], fetch=_fetch_text) -> List[Dict]:
    """Which free source lists each named company (case / punctuation insensitive)."""
    key = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())          # noqa: E731
    out = []
    for label, warm, url in FREE_IPO_SOURCES:
        code, text = fetch(url, warm)
        flat = key(text)
        out.append({"source": label, "url": url, "status": code, "bytes": len(text),
                    "found": [n for n in names if key(n) and key(n) in flat]})
    return out


def ipo_sources_report(names: Optional[List[str]] = None) -> str:
    import datetime as _dt
    from research import live_tracker_data as LT
    today = _dt.datetime.now(LT.IST).date()
    lines = ["## IPO data sources: upcoming / open issues", ""]
    if names:
        lines += [f"### Which free source lists {', '.join(names)}", "", "| Source | HTTP | Size | Lists |", "|---|---|---|---|"]
        for r in find_in_sources(names):
            lines.append(f"| {r['source']} | {r['status']} | {r['bytes']} | {', '.join(r['found']) or '-'} |")
        lines.append("")
    try:
        paths = LT.discover_api_paths()
        lines.append(f"api.ipobulletin.com OpenAPI GET paths (no required params): {json.dumps(paths)}")
    except Exception as e:
        lines.append(f"api.ipobulletin.com: OpenAPI unavailable ({type(e).__name__})")
    base, hdr = LT._api_base(), LT._api_headers()
    try:
        spec = LT.http_get_json(f"{base}/openapi.json", headers=hdr) or {}
        ipo_paths = sorted(p for p in (spec.get("paths") or {}) if "ipo" in p.lower())
        lines.append(f"api.ipobulletin.com paths mentioning ipo: {ipo_paths}")
        for pth in ipo_paths:
            if "{" in pth:
                continue
            for q in ("", "?status=upcoming", "?status=open"):
                try:
                    data = LT.http_get_json(f"{base}{pth}{q}", headers=hdr)
                    recs, _ = LT.records(data)
                    names = [str(LT.first(r, "name", "company_name", "companyName", "ipo_name") or "")[:40] for r in recs[:15]]
                    lines.append(f"- {pth}{q}: {len(recs)} record(s): {names}")
                except Exception as e:
                    lines.append(f"- {pth}{q}: {type(e).__name__} {str(e)[:80]}")
    except Exception as e:
        lines.append(f"api.ipobulletin.com openapi.json: {type(e).__name__}")
    for label, url in (("exchange feed", "https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json"),
                       ("IPOFetch", LT.IPOFETCH_FEED_URL)):
        try:
            d = LT.http_get_json(url) or {}
            ipos = d.get("ipos", [])
            cur = [f"{i.get('status')}:{i.get('companyName')}" for i in ipos
                   if i.get("status") in ("open", "upcoming") or str(i.get("issueStartDate") or i.get("openDate") or "") >= today.isoformat()]
            lines.append(f"- {label} ({d.get('generatedAt')}): {len(ipos)} issue(s); open/upcoming: {cur}; "
                         f"sources: {json.dumps(d.get('sources', {}))[:300]}")
        except Exception as e:
            lines.append(f"- {label}: {type(e).__name__}")
    return "\n".join(lines) + "\n"


def main(argv=None, get=None, post=None, resolve=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=["topics", "menu", "ipo-sources", "urls"])
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--report", default="")
    ap.add_argument("--find", default="HD Fire Protect,EverBrands", help="ipo-sources: company names to look for; urls: site paths to check")
    a = ap.parse_args(argv)
    get = get or (lambda p: _wp_request(p))
    post = post or (lambda p, b: _wp_request(p, b))
    from config import WP_URL
    site_host = (urllib.parse.urlsplit(WP_URL).hostname or "").lower().replace("www.", "")
    if a.what == "urls":
        text = check_urls([u for u in (a.find or "").split(",") if u.strip()], WP_URL, resolve or final_url)
    elif a.what == "ipo-sources":
        text = ipo_sources_report([n.strip() for n in (a.find or "").split(",") if n.strip()])
    elif a.what == "topics":
        rows = find_topic_posts(get, site_host)
        drafted = []
        if a.execute:
            for r in rows:
                if not r["primary"]:
                    try:
                        if post(f"wp/v2/posts/{r['id']}", {"status": "draft"}).get("status") == "draft":
                            drafted.append(r["id"])
                    except Exception as e:
                        print(f"[REVIEW] #{r['id']} not drafted ({type(e).__name__})")
        text = topics_report(rows, drafted, a.execute)
    else:
        items = menu_review(get, resolve or final_url)
        lines = [f"## Menu links that redirect ({'executed' if a.execute else 'dry run'})", "",
                 f"{len(items)} menu link(s) redirect.", "", "| Menu item | Title | Link | Status | Final URL | Done |",
                 "|---:|---|---|---|---|---|"]
        for it in items:
            done = ""
            if a.execute:
                try:
                    body = {"url": it["final"]} if it["type"] == "custom" else {"type": "custom", "url": it["final"]}
                    post(f"wp/v2/menu-items/{it['id']}", body)
                    done = "updated"
                except Exception as e:
                    done = f"failed ({type(e).__name__})"
            lines.append(f"| {it['id']} | {it['title']} | {it['url']} | {it['status']} | {it['final']} | {done} |")
        text = "\n".join(lines) + "\n"
    print(text)
    if a.report:
        Path(a.report).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
