"""
Retire posts by ID (owner-confirmed lists): each post becomes a DRAFT (never deleted) and its old URL 301s to the
company's stock hub (/stock/<symbol>/), or to /ipo/ when there is no stock hub (ipob-hubs 1.3.0,
POST /wp-json/ipob/v1/post-retirements). Posts that are already drafts only get the redirect.

The dry run prints, per post: status, title, the company the register matches, the listed-company audit verdict
and the redirect target, and changes nothing. Every run is logged to data/retire_log.jsonl (IDs, paths, targets).

    python tools/retire_posts.py --ids 4872,892            # dry run
    python tools/retire_posts.py --ids 4872,892 --execute  # draft + 301
"""
from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from quality import publish_rules as rules  # noqa: E402
from research import listed_register as L  # noqa: E402
from tools.audit_listed_posts import KEEP_IDS  # noqa: E402

LOG = ROOT / "data" / "retire_log.jsonl"


def _wp(path: str, body: Optional[Dict] = None):
    import urllib.request
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    req = urllib.request.Request(f"{WP_URL.rstrip('/')}/wp-json/{path}", method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={**get_auth_header(), "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def _title(p: Dict) -> str:
    t = p.get("title") or {}
    return html.unescape(re.sub(r"<[^>]+>", "", t.get("raw") or t.get("rendered") or "")).strip()


def describe(post: Dict, reg: Dict, cats: Dict[int, str]) -> Dict:
    """Title, register match (symbol) and the audit verdict at the post's own publish date."""
    from content.dedup import extract_entity_from_title
    title = _title(post)
    entity = extract_entity_from_title(title) or ""
    hit = L.lookup(entity, reg) if entity else None
    names = [cats.get(c, "") for c in post.get("categories") or []]
    cat = "IPO News & Analysis" if "IPO News & Analysis" in names else (names[0] if names else "")
    day = _dt.date.fromisoformat(str(post.get("date", ""))[:10])
    ok, why = rules.check_not_already_listed(title, "", "", cat, today=day, reg=reg, unknown_date_blocks=False)
    return {"id": post["id"], "status": post.get("status"), "date": str(post.get("date", ""))[:10], "title": title,
            "category": cat, "entity": entity, "symbol": (hit or {}).get("symbol", ""),
            "match": (hit or {}).get("name", ""), "audit": "flags it" if not ok else "passes it", "why": why}


def resolve_specific_target(d: Dict, stock_slugs: Dict[str, int], ipo_slugs: Dict[str, int]) -> str:
    """Resolves a specific 301 target path (/stock/<slug>/, /ipo/<slug>/, or /listed-ipos/) for a retired post."""
    sym = (d.get("symbol") or "").lower().strip()
    if sym and stock_slugs.get(sym, 0) >= 1:
        return f"/stock/{sym}/"

    raw_entity = d.get("entity") or ""
    raw_slug = re.sub(r"[^a-z0-9]+", "-", raw_entity.lower()).strip("-")
    # Strip corporate suffixes (limited, ltd, private, pvt, corp, corporation) but preserve distinguishing tokens like 'india'
    semi_clean_entity = re.sub(r"\b(limited|ltd|private|pvt|corp|corporation)\b", "", raw_entity, flags=re.I)
    semi_slug = re.sub(r"[^a-z0-9]+", "-", semi_clean_entity.lower()).strip("-")

    # Cleaned entity variant (stripping 'india')
    clean_entity = re.sub(r"\b(limited|ltd|india|private|pvt|corp|corporation)\b", "", raw_entity, flags=re.I)
    entity_slug = re.sub(r"[^a-z0-9]+", "-", clean_entity.lower()).strip("-")

    candidates = []
    # 1. Raw / semi-cleaned slug first (preserves 'India' or exact brand name)
    for s in (raw_slug, semi_slug):
        if s:
            for cand in (f"{s}-ipo", s):
                if cand not in candidates:
                    candidates.append(cand)

    # 2. Cleaned slug second (fallback without 'India')
    if entity_slug:
        for cand in (f"{entity_slug}-ipo", entity_slug):
            if cand not in candidates:
                candidates.append(cand)

    for cand in candidates:
        if ipo_slugs.get(cand, 0) >= 1:
            return f"/ipo/{cand}/"
        if stock_slugs.get(cand, 0) >= 1:
            return f"/stock/{cand}/"
    if sym:
        return "/listed-ipos/"
    return "/ipo/"


def load_generic_retired_ids(log_path: Path = LOG) -> List[int]:
    """Returns post IDs from data/retire_log.jsonl whose current redirect target is generic /ipo/."""
    if not log_path.exists():
        return []
    latest_to: Dict[int, str] = {}
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not row.get("execute"):
            continue
        for it in row.get("items", []):
            pid = it.get("id")
            if pid and it.get("to"):
                latest_to[int(pid)] = it["to"]
    return [pid for pid, to in latest_to.items() if to == "/ipo/"]


def main(argv=None, wp: Callable = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ids", default="", help="comma-separated post IDs")
    ap.add_argument("--target", "--to", dest="target", default="", help="explicit redirect target path")
    ap.add_argument("--fix-retired-targets", action="store_true",
                    help="upgrade retired posts in data/retire_log.jsonl that currently 301 to generic /ipo/")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--report", default="")
    a = ap.parse_args(argv)
    wp = wp or _wp
    if a.fix_retired_targets and not a.ids.strip():
        ids = load_generic_retired_ids()
    else:
        if not a.ids.strip():
            ap.error("--ids or --fix-retired-targets is required")
        ids = [int(x) for x in re.split(r"[,\s]+", a.ids.strip()) if x]
    kept = [i for i in ids if i in KEEP_IDS]
    if kept:
        print(f"[RETIRE] {', '.join(map(str, kept))} stay live (owner keep-list); left out")
        ids = [i for i in ids if i not in KEEP_IDS]
    reg = L.load()
    cats = {c["id"]: c.get("name", "") for c in (wp("wp/v2/categories?per_page=100&_fields=id,name") or [])}
    stock_slugs: Dict[str, int] = {}
    ipo_slugs: Dict[str, int] = {}
    if a.fix_retired_targets:
        try:
            page = 1
            while page <= 50:
                batch = wp(f"wp/v2/stocks?per_page=100&page={page}&_fields=slug,count") or []
                if not batch:
                    break
                for t in batch:
                    stock_slugs[t["slug"]] = int(t.get("count") or 0)
                if len(batch) < 100:
                    break
                page += 1
            if page > 50:
                print("[WARN] Taxonomy pagination reached maximum page cap (50) for stocks")
        except Exception as e:
            print(f"[WARN] Failed to fetch taxonomy page {page} for stocks: {e}")
        try:
            page = 1
            while page <= 50:
                batch = wp(f"wp/v2/ipos?per_page=100&page={page}&_fields=slug,count") or []
                if not batch:
                    break
                for t in batch:
                    ipo_slugs[t["slug"]] = int(t.get("count") or 0)
                if len(batch) < 100:
                    break
                page += 1
            if page > 50:
                print("[WARN] Taxonomy pagination reached maximum page cap (50) for ipos")
        except Exception as e:
            print(f"[WARN] Failed to fetch taxonomy page {page} for ipos: {e}")
    rows, items = [], []
    for pid in ids:
        try:
            post = wp(f"wp/v2/posts/{pid}?context=edit&_fields=id,status,date,title,categories,link")
        except Exception as e:
            rows.append({"id": pid, "status": f"unreadable ({type(e).__name__})"})
            continue
        d = describe(post, reg, cats)
        d["path"] = urllib.parse.urlparse(post.get("link", "")).path if post.get("link") else ""
        rows.append(d)
        item_payload = {"id": pid, "symbol": d["symbol"]}
        if a.target:
            item_payload["to"] = a.target
        elif a.fix_retired_targets:
            target = resolve_specific_target(d, stock_slugs, ipo_slugs)
            if target != "/ipo/":
                item_payload["to"] = target
        elif not d.get("symbol") and d.get("entity"):
            try:
                import sqlite3
                con = sqlite3.connect(ROOT / "data" / "published.db")
                cur = con.cursor()
                cur.execute("SELECT wp_post_id FROM published_articles WHERE entity = ? AND wp_post_id != ? AND status = 'publish' ORDER BY wp_post_id ASC LIMIT 1",
                            (d["entity"], pid))
                row = cur.fetchone()
                if row and row[0]:
                    keep_post = wp(f"wp/v2/posts/{row[0]}?_fields=link")
                    if keep_post and keep_post.get("link"):
                        item_payload["to"] = urllib.parse.urlparse(keep_post["link"]).path
            except Exception:
                pass
        items.append(item_payload)
    try:
        res = wp("ipob/v1/post-retirements", {"items": items, "dry_run": not a.execute}) if items else {"items": []}
    except Exception as e:                       # ipob-hubs 1.3.0 not uploaded yet: report only
        if a.execute:
            raise
        print(f"[RETIRE] redirect endpoint unavailable ({type(e).__name__}; upload ipob-hubs 1.3.0); listing posts only")
        res = {"items": [{"id": i["id"], "skipped": "ipob-hubs 1.3.0 not active"} for i in items]}
    by_id = {r.get("id"): r for r in res.get("items", [])}
    for item in items:
        iid = item.get("id")
        if iid in by_id:
            r = by_id[iid]
            if item.get("to") and (not r.get("to") or r.get("to") == "/ipo/" or r.get("skipped") == "invalid target path"):
                r["to"] = item["to"]
                r.pop("skipped", None)
            d_match = next((rw for rw in rows if rw["id"] == iid), None)
            if d_match and d_match.get("path") and not r.get("path"):
                r["path"] = d_match["path"]
            if "was" not in r and d_match:
                r["was"] = d_match.get("status")
    lines = [f"## Retire posts ({'executed' if a.execute else 'dry run'})", "",
             "| Post | Status | Published | Category | Title | Register match | Audit | Redirect |", "|---:|---|---|---|---|---|---|---|"]
    for d in rows:
        r = by_id.get(d["id"], {})
        to = r.get("to") or f"skipped: {r.get('skipped', 'n/a')}"
        lines.append(f"| {d['id']} | {d.get('status', '')} | {d.get('date', '')} | {d.get('category', '')} | {d.get('title', '')[:70]} | "
                     f"{d.get('match') or '-'} {('(' + d['symbol'] + ')') if d.get('symbol') else ''} | {d.get('audit', '')} | "
                     f"{r.get('path', '')} → {to} |")
    text = "\n".join(lines) + "\n"
    print(text)
    if a.report:
        Path(a.report).write_text(text, encoding="utf-8")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": _dt.datetime.now(rules.IST).isoformat(timespec="seconds"), "execute": a.execute,
                             "items": res.get("items", [])}, ensure_ascii=False) + "\n")
    return 0 if all("skipped" not in r for r in res.get("items", [])) else 1


if __name__ == "__main__":
    sys.exit(main())
