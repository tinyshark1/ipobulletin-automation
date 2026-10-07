"""
Remove table rows with no data ("N/A (Specific data not provided)", "Not available", "—") from given posts.

Uses content/empty_rows.drop_empty_rows, the same cleaner new articles go through. Only the listed post ids
are touched (no bulk scan). Dry run by default; writes only with --execute. Every planned / applied change is
appended to data/empty_rows_log.jsonl. Nothing is deleted except the empty rows themselves; the previous
content stays in WordPress revisions.

    python tools/clean_empty_rows.py --post-ids 4667             # dry run
    python tools/clean_empty_rows.py --post-ids 4667 --execute   # apply
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from content.empty_rows import drop_empty_rows  # noqa: E402

LOG_FILE = ROOT / "data" / "empty_rows_log.jsonl"


def _wp():
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    return WP_URL.rstrip("/"), get_auth_header


def _request(method: str, url: str, body: Dict | None = None) -> Any:
    _, auth = _wp()
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={**auth(), "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def plan(post_ids: List[int], get: Callable[[str], Any], base: str) -> List[Dict]:
    out = []
    for pid in post_ids:
        post = get(f"{base}/wp-json/wp/v2/posts/{pid}?context=edit&_fields=id,title,content,link")
        raw = (post.get("content") or {}).get("raw") or ""
        cleaned, n = drop_empty_rows(raw)
        out.append({"id": pid, "title": ((post.get("title") or {}).get("raw") or "")[:120],
                    "link": post.get("link", ""), "rows_dropped": n, "content": cleaned})
    return out


def log(entry: Dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main(argv=None, get=None, post=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--post-ids", required=True, help="comma-separated post ids")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args(argv)
    ids = [int(x) for x in a.post_ids.replace(" ", "").split(",") if x]
    base, _ = _wp()
    get = get or (lambda u: _request("GET", u))
    post = post or (lambda u, b: _request("POST", u, b))
    now = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    for item in plan(ids, get, base):
        action = "none" if not item["rows_dropped"] else ("applied" if a.execute else "planned")
        print(f"#{item['id']} {item['title']!r}: {item['rows_dropped']} empty row(s) -> {action}")
        if item["rows_dropped"] and a.execute:
            post(f"{base}/wp-json/wp/v2/posts/{item['id']}", {"content": item["content"]})
        log({"at": now, "id": item["id"], "rows_dropped": item["rows_dropped"], "action": action})
    return 0


if __name__ == "__main__":
    sys.exit(main())
