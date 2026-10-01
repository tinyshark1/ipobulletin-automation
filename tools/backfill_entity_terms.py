"""
Backfill IPO / stock / index hub terms (ipob-hubs plugin) onto existing posts.

Dry run by default: writes a report and never touches WordPress.
  data/entity_backfill_report.csv     post id, title, proposed terms, confidence, review note
  data/entity_duplicate_clusters.csv  per IPO, groups of near-duplicate posts (for a later merge + 301)
--execute applies the terms (only after the user approves), 1 post per second, resumable:
every done post id is appended to data/entity_backfill_log.jsonl and skipped on the next run.

    python tools/backfill_entity_terms.py                  # dry run from WordPress (REST)
    python tools/backfill_entity_terms.py --source db      # dry run offline from data/published.db
    python tools/backfill_entity_terms.py --execute        # apply (needs approval; WordPress source only)
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import html
import json
import re
import sqlite3
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REPORT = ROOT / "data" / "entity_backfill_report.csv"
CLUSTERS = ROOT / "data" / "entity_duplicate_clusters.csv"
LOG = ROOT / "data" / "entity_backfill_log.jsonl"
THROTTLE_SECONDS = 1.0
DUP_TITLE_SIMILARITY = 88      # rapidfuzz token_set_ratio
DUP_SAME_STORY_DAYS = 0        # same story type on the same day also counts


# ---------------------------------------------------------------- sources
def posts_from_db(db: Path = ROOT / "data" / "published.db") -> List[Dict]:
    con = sqlite3.connect(str(db))
    rows = con.execute("select wp_post_id, title, published_at from published_articles "
                       "where wp_post_id is not null order by published_at").fetchall()
    return [{"id": int(r[0]), "title": r[1] or "", "date": str(r[2] or "")[:19]} for r in rows]


def posts_from_wp(get: Callable[[str], object] = None, base: Optional[str] = None) -> List[Dict]:
    from publisher.hub_terms import http_json, _wp
    base = base or _wp()[0]
    get = get or (lambda url: http_json("GET", url))
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({"per_page": 100, "page": page, "status": "publish", "orderby": "date",
                                    "order": "asc", "_fields": "id,title,date"})
        res = get(f"{base}/wp-json/wp/v2/posts?{q}")
        rows = res["data"] if isinstance(res, dict) and res.get("status") == 200 else None
        if not rows:
            break
        out += [{"id": p["id"], "title": html.unescape(p["title"]["rendered"]), "date": p["date"][:19]} for p in rows]
        if len(rows) < 100:
            break
        page += 1
    return out


# ---------------------------------------------------------------- planning
def plan(posts: Iterable[Dict], resolve: Callable[[str], Dict] = None) -> List[Dict]:
    if resolve is None:
        from research.entity_terms import resolve_terms as resolve
    rows = []
    for p in posts:
        r = resolve(p["title"])
        rows.append({
            "post_id": p["id"], "title": p["title"], "date": p["date"],
            "ipo": (r["ipo"] or {}).get("slug", ""), "ipo_name": (r["ipo"] or {}).get("name", ""),
            "stock": (r["stock"] or {}).get("slug", ""), "indices": ";".join(i["slug"] for i in r["indices"]),
            "confidence": r["confidence"] if (r["ipo"] or r["stock"] or r["indices"]) else "",
            "review": r.get("review") or "", "_resolved": r,
        })
    return rows


def _day(s: str) -> Optional[_dt.date]:
    try:
        return _dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def duplicate_clusters(rows: List[Dict]) -> List[Dict]:
    """Per IPO: connected groups of posts with near-identical titles, or the same story type within a day."""
    from rapidfuzz import fuzz
    from media.scene_image_engine import classify_story
    by_ipo: Dict[str, List[Dict]] = {}
    for r in rows:
        if r["ipo"]:
            by_ipo.setdefault(r["ipo"], []).append(r)
    clusters = []
    for slug, posts in by_ipo.items():
        if len(posts) < 2:
            continue
        n = len(posts)
        parent = list(range(n))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        best = {}
        stories = [classify_story(p["title"]) for p in posts]
        for i in range(n):
            for j in range(i + 1, n):
                sim = fuzz.token_set_ratio(posts[i]["title"], posts[j]["title"])
                di, dj = _day(posts[i]["date"]), _day(posts[j]["date"])
                same_story = stories[i] == stories[j] and di and dj and abs((di - dj).days) <= DUP_SAME_STORY_DAYS
                if sim >= DUP_TITLE_SIMILARITY or same_story:
                    a, b = find(i), find(j)
                    parent[a] = b
                    best[(min(i, j), max(i, j))] = (sim, "similar title" if sim >= DUP_TITLE_SIMILARITY else f"same story ({stories[i]}) same day")
        groups: Dict[int, List[int]] = {}
        for i in range(n):
            groups.setdefault(find(i), []).append(i)
        for members in groups.values():
            if len(members) < 2:
                continue
            pairs = [v for (a, b), v in best.items() if a in members and b in members]
            clusters.append({
                "ipo": slug, "posts": len(members),
                "post_ids": ";".join(str(posts[i]["post_id"]) for i in members),
                "dates": ";".join(posts[i]["date"][:10] for i in members),
                "titles": " || ".join(posts[i]["title"] for i in members),
                "max_title_similarity": max(p[0] for p in pairs) if pairs else "",
                "reasons": ";".join(sorted({p[1] for p in pairs})),
            })
    clusters.sort(key=lambda c: (-c["posts"], c["ipo"]))
    return clusters


def write_reports(rows: List[Dict], clusters: List[Dict], report: Path = REPORT, cluster_file: Path = CLUSTERS) -> None:
    report.parent.mkdir(parents=True, exist_ok=True)
    cols = ["post_id", "title", "date", "ipo", "ipo_name", "stock", "indices", "confidence", "review"]
    with report.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with cluster_file.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ipo", "posts", "post_ids", "dates", "titles", "max_title_similarity", "reasons"])
        w.writeheader()
        w.writerows(clusters)


def summary(rows: List[Dict], clusters: List[Dict]) -> Dict:
    tagged = [r for r in rows if r["ipo"] or r["stock"] or r["indices"]]
    return {
        "posts_scanned": len(rows),
        "posts_tagged": len(tagged),
        "ipo_hubs": len({r["ipo"] for r in rows if r["ipo"]}),
        "stock_hubs": len({r["stock"] for r in rows if r["stock"]}),
        "index_hubs": len({i for r in rows for i in r["indices"].split(";") if i}),
        "posts_with_ipo": sum(1 for r in rows if r["ipo"]),
        "posts_for_review": sum(1 for r in rows if r["review"]),
        "duplicate_clusters": len(clusters),
        "posts_in_duplicate_clusters": sum(c["posts"] for c in clusters),
    }


# ---------------------------------------------------------------- execute
def done_ids(log: Path = LOG) -> set:
    if not log.exists():
        return set()
    out = set()
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
            if e.get("ok"):
                out.add(int(e["post_id"]))
        except Exception:
            continue
    return out


def execute(rows: List[Dict], assign: Callable[[int, Dict], Dict] = None, sleep: Callable[[float], None] = time.sleep,
            log: Path = LOG, only: Optional[set] = None) -> int:
    if assign is None:
        from publisher.hub_terms import assign_terms as assign
    skip = done_ids(log)
    todo = [r for r in rows if (r["ipo"] or r["stock"] or r["indices"]) and int(r["post_id"]) not in skip
            and (not only or int(r["post_id"]) in only)]
    log.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    for i, r in enumerate(todo):
        if i:
            sleep(THROTTLE_SECONDS)
        assigned = assign(int(r["post_id"]), r["_resolved"])
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                                "post_id": r["post_id"], "assigned": assigned, "ok": bool(assigned)}) + "\n")
        n += bool(assigned)
        print(f"[EXECUTE] post {r['post_id']}: {'OK' if assigned else 'FAILED'}")
    print(f"{n} of {len(todo)} posts tagged ({len(skip)} already done earlier, skipped).")
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["wp", "db"], default="wp")
    ap.add_argument("--execute", action="store_true", help="apply terms in WordPress (default: dry run)")
    ap.add_argument("--report", type=Path, default=REPORT)
    ap.add_argument("--clusters", type=Path, default=CLUSTERS)
    ap.add_argument("--post-ids", default="", help="comma-separated post IDs: execute only these (e.g. to retry a failure)")
    args = ap.parse_args(argv)
    only = {int(x) for x in args.post_ids.replace(" ", "").split(",") if x.isdigit()}
    if args.execute and args.source != "wp":
        print("--execute needs --source wp")
        return 2
    try:
        posts = posts_from_db() if args.source == "db" else posts_from_wp()
    except Exception as e:
        print(f"[ERROR] could not load posts: {type(e).__name__}: {str(e)[:200]}")
        return 1
    rows = plan(posts)
    clusters = duplicate_clusters(rows)
    write_reports(rows, clusters, args.report, args.clusters)
    s = summary(rows, clusters)
    print(json.dumps(s, indent=1))
    print(f"Report: {args.report}\nDuplicate clusters: {args.clusters}")
    if args.execute:
        execute(rows, only=only or None)
    else:
        print("Dry run: nothing was changed. Re-run with --execute (WordPress source) after approval.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
