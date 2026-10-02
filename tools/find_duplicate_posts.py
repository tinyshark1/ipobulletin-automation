"""
Duplicate-merge audit (READ ONLY): IPOs with 2+ near-identical posts.

A group is posts about the same IPO (same /ipo/ hub term, else the same company in an "IPO" headline) whose text
overlaps strongly and where the later post adds no new milestone fact (GMP, subscription, price band / dates,
allotment, listing; content/fact_signals.py). Per group the strongest post is proposed to keep (most facts, then
most complete text, then oldest); the others are proposed as redirect-from. Click data is not available to the
pipeline, so it is not used.

Nothing is changed: no redirects, edits or deletions. The report is for the owner to approve.

    python tools/find_duplicate_posts.py --days 365 --report duplicate_report.md
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from content import fact_signals as fs  # noqa: E402

MIN_SIMILARITY = 0.30          # 5-word shingle Jaccard of the plain text
TITLE_SIMILARITY = 0.60        # or: headline word Jaccard (short posts)
STOP = {"ipo", "the", "a", "an", "of", "and", "to", "in", "for", "on", "with", "&", "vs", "is", "at", "by", "its"}


def _title(p: Dict) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))).strip()


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z0-9₹%.]+", text.lower())


def shingles(text: str, k: int = 5) -> set:
    w = _words(text)
    return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def company_key(p: Dict) -> Optional[str]:
    ipos = p.get("ipos") or []
    if ipos:
        return f"hub:{sorted(ipos)[0]}"
    t = _title(p)
    if not re.search(r"\bIPO\b", t):
        return None
    from content.dedup import extract_entity_from_title
    name = extract_entity_from_title(re.sub(r"^(?:ipo (?:preview|update|news|alert)\s*:\s*)", "", t, flags=re.I))
    name = re.sub(r"[^a-z0-9 ]", "", name.lower())
    name = " ".join(w for w in name.split() if w not in STOP and w not in {"ltd", "limited", "india"})
    return f"name:{name}" if len(name) >= 3 else None


def strength(p: Dict) -> tuple:
    f = p["_facts"]
    return (sum(len(v) for v in f.values()), min(p["_wordcount"], 2500), -p["_ts"])


def find_groups(posts: List[Dict]) -> List[Dict]:
    by_key: Dict[str, List[Dict]] = {}
    for p in posts:
        k = company_key(p)
        if not k:
            continue
        body = fs.plain((p.get("content") or {}).get("rendered", ""))
        p["_facts"], p["_sh"], p["_wordcount"] = fs.facts(body), shingles(body), len(_words(body))
        p["_tw"] = set(_words(_title(p))) - STOP
        p["_ts"] = int(re.sub(r"\D", "", p.get("date", "0"))[:12] or 0)
        by_key.setdefault(k, []).append(p)
    groups = []
    for k, ps in by_key.items():
        if len(ps) < 2:
            continue
        ps.sort(key=lambda p: p["_ts"])
        parent = {p["id"]: p["id"] for p in ps}

        def root(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        why: Dict[int, str] = {}
        for j, later in enumerate(ps):
            for earlier in ps[:j]:
                sim = jaccard(later["_sh"], earlier["_sh"])
                tsim = jaccard(later["_tw"], earlier["_tw"])
                if (sim >= MIN_SIMILARITY or tsim >= TITLE_SIMILARITY) and not fs.new_facts(later["_facts"], earlier["_facts"]):
                    parent[root(later["id"])] = root(earlier["id"])
                    why.setdefault(later["id"], f"text {sim:.0%} / headline {tsim:.0%} like #{earlier['id']}, no new facts")
        clusters: Dict[int, List[Dict]] = {}
        for p in ps:
            clusters.setdefault(root(p["id"]), []).append(p)
        for members in clusters.values():
            if len(members) < 2:
                continue
            keep = max(members, key=strength)
            groups.append({"key": k, "keep": keep, "redirect": [m for m in members if m is not keep], "why": why})
    groups.sort(key=lambda g: -len(g["redirect"]))
    return groups


def fetch_posts(days: int, get: Callable[[str], Any], base: str) -> List[Dict]:
    import datetime as _dt
    after = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({"after": after, "per_page": 100, "page": page, "status": "publish",
                                    "_fields": "id,date,link,title,content,ipos"})
        try:
            batch = get(f"{base}/wp-json/wp/v2/posts?{q}")
        except Exception as e:                      # past the last page WordPress answers 400
            if page > 1 and "400" in str(e):
                break
            raise
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def report(groups: List[Dict], scanned: int) -> str:
    n = sum(len(g["redirect"]) for g in groups)
    lines = ["## Duplicate-merge proposal (dry run, nothing changed)", "",
             f"Scanned {scanned} published post(s). {len(groups)} group(s), {n} post(s) proposed to redirect "
             "to the kept post. Keep = most milestone facts, then most complete text (click data not available).", "",
             "| # | Keep (post) | Redirect from | Why |", "|---:|---|---|---|"]
    for i, g in enumerate(groups, 1):
        k = g["keep"]
        keep = f"#{k['id']} {_title(k)[:80]} ({k.get('date', '')[:10]})<br>{k.get('link', '')}"
        red = "<br>".join(f"#{r['id']} {_title(r)[:80]} ({r.get('date', '')[:10]})<br>{r.get('link', '')}" for r in g["redirect"])
        why = "<br>".join(g["why"].get(r["id"], "same story, no new facts") for r in g["redirect"])
        lines.append(f"| {i} | {keep} | {red} | {why} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--report", default="")
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv)
    from config import WP_URL
    from tools.backfill_alt_text import http_get_json
    posts = fetch_posts(args.days, http_get_json, WP_URL.rstrip("/"))
    groups = find_groups(posts)
    text = report(groups, len(posts))
    print(text)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps([{"keep": g["keep"]["id"], "redirect_from": [r["id"] for r in g["redirect"]]}
                                               for g in groups], indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
