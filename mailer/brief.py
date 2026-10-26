"""
Morning Brief (daily, 07:30 IST): data collection and rendering.

Sections (each omitted when it has nothing to show, never "N/A"):
  TODAY ON DALAL STREET  issues opening / closing today, allotment out today, listing today
                         (api.ipobulletin.com /api/v1/ipos/upcoming, then the NSE/BSE exchange feed the trackers use)
  GMP SNAPSHOT           unofficial, with "Data as of <IST>" (research.live_tracker_data, same rules as the tracker page)
  TOP STORIES            6-8 posts from the last 24 h via WP REST (thumbnail, headline, one-line summary, Read link)
  LEARN                  one IPO Guides explainer
Links to IPO hub pages (ipob-hubs) are added where the hub exists.

Sunday Roundup (weekly=True): top stories of the last 7 days, spread across the days (newest day first,
round-robin), plus the Learn link; no Dalal Street or GMP sections.
"""
from __future__ import annotations

import datetime as _dt
import urllib.parse
from typing import Callable, Dict, List, Optional

from mailer import links, render, settings
from research import live_tracker_data as ltd
from research.entity_terms import clean_company, hub_slug

IST = ltd.IST
MIN_STORIES = 2
MAX_STORIES = 8
MAX_WEEKLY_STORIES = 10
GUIDES_CATEGORY_SLUG = "ipo-guides"
EVENT_ORDER = ("Opens", "Closes", "Allotment", "Lists")
EVENT_FIELDS = {
    "Opens": ("open_date", "issue_open_date", "openDate", "issueStartDate"),
    "Closes": ("close_date", "issue_close_date", "closeDate", "issueEndDate"),
    "Allotment": ("allotment_date", "basis_of_allotment_date", "allotmentDate"),
    "Lists": ("listing_date", "listingDate"),
}

Fetch = Callable[[str, Dict[str, str]], object]


def _wp_get(path: str, params: Dict, fetch: Fetch):
    url = f"{settings.SITE_URL}/wp-json/{path}?" + urllib.parse.urlencode(params, doseq=True)
    try:
        return fetch(url, {})
    except Exception as e:
        code = getattr(e, "code", "")
        print(f"[BRIEF] {path} unavailable ({type(e).__name__}{' ' + str(code) if code else ''})")
        return None


LIVE_FETCH: Fetch = None     # fetch used by live_only() when none is passed (tests stub it; default: WordPress)


def live_only(stories: List[Dict], fetch: Fetch = None) -> List[Dict]:
    """Keeps only stories whose post is still published right now (work order C12: a post moved to draft after
    the brief was collected must not be sent). The public REST API returns published posts only. If the check
    itself fails, nothing is dropped silently: the stories are returned unchanged and a warning is printed."""
    fetch = fetch or LIVE_FETCH or ltd.http_get_json
    ids = [s["id"] for s in stories if s.get("id")]
    if not ids:
        return stories
    got = _wp_get("wp/v2/posts", {"include": ",".join(map(str, ids)), "per_page": 100, "status": "publish",
                                  "_fields": "id"}, fetch)
    if not isinstance(got, list):
        print("[BRIEF] live check unavailable; sending the collected stories")
        return stories
    live = {p.get("id") for p in got if isinstance(p, dict)}
    dropped = [s["id"] for s in stories if s.get("id") and s["id"] not in live]
    if dropped:
        print(f"[BRIEF] {len(dropped)} story/stories no longer published, left out: {dropped}")
    return [s for s in stories if not s.get("id") or s["id"] in live]


# ---- TODAY ON DALAL STREET --------------------------------------------------------------------------------
def todays_events(fetch: Fetch, today: _dt.date) -> List[Dict]:
    api, _ = ltd.records(ltd._safe(fetch, ltd._api_base() + ltd.UPCOMING_PATH, ltd._api_headers()))
    ipos, _, ok = ltd.exchange_feed(fetch)
    exch = [i for i in ipos if any(str(e).upper() in ok for e in (i.get("exchanges") or []))]
    seen, out = set(), []
    for src in (api, exch):
        for r in src:
            name = clean_company(str(ltd.first(r, "ipo_name", "name", "company_name", "companyName") or ""))
            name = name[:-4].strip() if name.lower().endswith(" ipo") else name
            if not name:
                continue
            board = ltd.board_of(ltd.first(r, "board", "segment", "series", "exchange_segment", "category"))
            for event, keys in EVENT_FIELDS.items():
                if ltd.parse_date(ltd.first(r, *keys)) != today:
                    continue
                key = (ltd.norm_name(name), event)
                if key in seen:
                    continue
                seen.add(key)
                out.append({"event": event, "name": name, "board": board, "slug": f"{hub_slug(name)}-ipo"})
    out.sort(key=lambda e: (EVENT_ORDER.index(e["event"]), e["name"].lower()))
    return out


# ---- GMP SNAPSHOT -----------------------------------------------------------------------------------------
def gmp_snapshot(fetch: Fetch, now: _dt.datetime, limit: int = 8) -> Optional[Dict]:
    tbl = ltd.collect(fetch, now).get("gmp") or {}
    rows = []
    for r in (tbl.get("rows") or [])[:limit]:
        pct = (r["gmp"] / r["price"] * 100) if r.get("price") else None
        rows.append({"name": clean_company(r["name"]), "board": r.get("board"), "price": r["price"], "gmp": r["gmp"],
                     "pct": pct, "slug": f"{hub_slug(clean_company(r['name']))}-ipo"})
    if not rows:
        return None
    return {"rows": rows, "as_of": ltd.fmt_ist(tbl["as_of"]), "sources": ", ".join(tbl.get("sources") or [])}


# ---- TOP STORIES / LEARN ----------------------------------------------------------------------------------
def _thumb(post: Dict) -> Optional[Dict]:
    media = ((post.get("_embedded") or {}).get("wp:featuredmedia") or [None])[0]
    if not isinstance(media, dict):
        return None
    sizes = (media.get("media_details") or {}).get("sizes") or {}
    for size in ("thumbnail", "medium", "full"):
        s = sizes.get(size)
        if isinstance(s, dict) and s.get("source_url"):
            w, h = s.get("width") or 0, s.get("height") or 0
            return {"url": s["source_url"], "height": round(120 * h / w) if w and h else 120,
                    "alt": render.clean_text(media.get("alt_text"), 200)}
    return None


def _ipo_hub(post: Dict) -> Optional[Dict]:
    for group in (post.get("_embedded") or {}).get("wp:term") or []:
        for t in group or []:
            if isinstance(t, dict) and t.get("taxonomy") == "ipob_ipo" and t.get("link"):
                return {"name": render.clean_text(t.get("name"), 80), "url": t["link"]}
    return None


def story(post: Dict, campaign: str) -> Dict:
    title = render.clean_text((post.get("title") or {}).get("rendered"), 160)
    thumb = _thumb(post)
    if thumb and not thumb["alt"]:
        thumb["alt"] = title
    hub = _ipo_hub(post)
    if hub:
        hub["url"] = links.with_utm(hub["url"], campaign)
    return {
        "id": post.get("id"),
        "title": title,
        "summary": render.clean_text((post.get("excerpt") or {}).get("rendered"), 160),
        "url": links.with_utm(post.get("link") or settings.SITE_URL, campaign),
        "thumb": thumb,
        "hub": hub,
    }


def top_stories(fetch: Fetch, now: _dt.datetime, campaign: str, exclude_category: Optional[int] = None,
                hours: int = 24, limit: int = MAX_STORIES) -> List[Dict]:
    after = (now - _dt.timedelta(hours=hours)).astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    params = {"after": after, "per_page": 100 if hours > 24 else 20, "orderby": "date", "order": "desc",
              "status": "publish", "_embed": "wp:featuredmedia,wp:term"}
    if exclude_category:
        params["categories_exclude"] = exclude_category
    posts = []
    for page in range(1, 4 if hours > 24 else 2):
        batch = _wp_get("wp/v2/posts", {**params, "page": page}, fetch)
        if not isinstance(batch, list) or not batch:
            break
        posts += batch
        if len(batch) < params["per_page"]:
            break
    out, seen = [], set()
    for p in posts:
        s = story(p, campaign)
        if s["title"] and s["title"].lower() not in seen:
            seen.add(s["title"].lower())
            s["day"] = str(p.get("date") or "")[:10]
            out.append(s)
    if hours <= 24:
        return out[:limit]
    by_day: Dict[str, List[Dict]] = {}
    for s in out:
        by_day.setdefault(s["day"], []).append(s)
    days = sorted(by_day, reverse=True)
    picked = []
    while len(picked) < limit and any(by_day[d] for d in days):
        for d in days:
            if by_day[d] and len(picked) < limit:
                picked.append(by_day[d].pop(0))
    return picked


def learn_link(fetch: Fetch, today: _dt.date, campaign: str, category_id: Optional[int]) -> Optional[Dict]:
    if not category_id:
        return None
    guides = _wp_get("wp/v2/posts", {"categories": category_id, "per_page": 50, "_fields": "id,title,excerpt,link"}, fetch)
    if not (isinstance(guides, list) and guides):
        return None
    g = guides[today.toordinal() % len(guides)]          # a different explainer each day
    return {"title": render.clean_text((g.get("title") or {}).get("rendered"), 140),
            "summary": render.clean_text((g.get("excerpt") or {}).get("rendered"), 160),
            "url": links.with_utm(g.get("link") or settings.SITE_URL, campaign)}


def guides_category_id(fetch: Fetch) -> Optional[int]:
    cats = _wp_get("wp/v2/categories", {"slug": GUIDES_CATEGORY_SLUG}, fetch)
    return cats[0]["id"] if isinstance(cats, list) and cats else None


def existing_hubs(fetch: Fetch, slugs: List[str]) -> Dict[str, str]:
    """slug -> hub URL for IPO hubs that exist (ipob-hubs REST base 'ipos'); {} if the plugin isn't there."""
    slugs = sorted(set(slugs))
    if not slugs:
        return {}
    # One comma-separated value: WordPress keeps only the last of repeated "slug=" parameters.
    terms = _wp_get("wp/v2/ipos", {"slug": ",".join(slugs[:100]), "per_page": 100, "_fields": "slug,link,count"}, fetch)
    return {t["slug"]: t["link"] for t in terms or [] if isinstance(t, dict) and t.get("link") and t.get("count")}


# ---- assemble ---------------------------------------------------------------------------------------------
def collect(now: Optional[_dt.datetime] = None, fetch: Fetch = None, weekly: bool = False) -> Dict:
    fetch = fetch or ltd.http_get_json
    now = (now or _dt.datetime.now(IST)).astimezone(IST)
    today = now.date()
    campaign = ("weekly-roundup-" if weekly else "morning-brief-") + today.isoformat()
    guides = guides_category_id(fetch)
    if weekly:
        stories = top_stories(fetch, now, campaign, exclude_category=guides, hours=24 * 7, limit=MAX_WEEKLY_STORIES)
        events, gmp = [], None
    else:
        stories = top_stories(fetch, now, campaign, exclude_category=guides)
        events = todays_events(fetch, today)
        gmp = gmp_snapshot(fetch, now)
    hubs = existing_hubs(fetch, [e["slug"] for e in events] + [r["slug"] for r in (gmp or {}).get("rows", [])])
    for row in events + (gmp or {}).get("rows", []):
        row["hub_url"] = links.with_utm(hubs[row["slug"]], campaign) if row["slug"] in hubs else None
    return {"date": today, "now": now, "campaign": campaign, "events": events, "gmp": gmp, "weekly": weekly,
            "stories": stories, "learn": learn_link(fetch, today, campaign, guides)}


def preheader(brief: Dict) -> str:
    counts = {}
    for e in brief["events"]:
        counts[e["event"]] = counts.get(e["event"], 0) + 1
    phrases = {"Opens": ("IPO opens", "IPOs open"), "Closes": ("IPO closes", "IPOs close"),
               "Allotment": ("allotment out", "allotments out"), "Lists": ("listing", "listings")}
    parts = [f"{n} {phrases[k][n > 1]} today" for k, n in counts.items() if k in phrases][:2]
    if brief["stories"]:
        parts.append(brief["stories"][0]["title"])
    return " · ".join(parts)


def title(brief: Dict) -> str:
    return "Sunday Roundup" if brief.get("weekly") else "Morning Brief"


def subject(brief: Dict) -> str:
    lead = brief["stories"][0]["title"] if brief["stories"] else "Today's IPO news"
    d = brief["date"]
    day_mon = f"{d.day} {d.strftime('%b')}"
    return f"{title(brief)} · {day_mon} · {render.clean_text(lead, 70)}"


def render_brief(brief: Dict, email: str, secret: str = None, site: str = None) -> tuple:
    """(subject, html, text) for one recipient (the footer links are personal)."""
    subj = subject(brief)
    ctx = render.base_context(email, subj, preheader(brief), title(brief), secret, site)
    d = brief["date"]
    if brief.get("weekly"):
        week_start = d - _dt.timedelta(days=6)
        date_label = f"{week_start.day} {week_start.strftime('%b')} – {d.day} {d.strftime('%B %Y')}"
    else:
        time_label = brief["now"].strftime("%H:%M") + " IST"
        date_label = f"{d.strftime('%A')}, {d.day} {d.strftime('%B %Y')} · {time_label}"
    ctx.update({
        "title": title(brief), "weekly": bool(brief.get("weekly")),
        "date_label": date_label,
        "stories_heading": "This week's top stories" if brief.get("weekly") else "Top stories",
        "events": brief["events"], "gmp": brief["gmp"], "stories": brief["stories"], "learn": brief["learn"],
        "gmp_note": "GMP is an unofficial grey-market indication, not published by SEBI, NSE or BSE, and does not predict listing gains.",
        "upcoming_url": links.with_utm(f"{site or settings.SITE_URL}/upcoming-ipos/", brief["campaign"]),
    })
    html_out, text_out = render.render("brief", ctx)
    return subj, html_out, text_out

