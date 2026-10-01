"""
Backfill EMPTY alt text on featured images of posts from the last N days (default 30).

Only media whose alt_text is empty are touched; existing alt text and captions are never changed.
The alt text is a short factual description of the generic scene plus the article topic
(media/scene_image_engine.describe_image), never company or brand names:
  * scene images: rebuilt from data/scene_history.json (matched on the image's slug);
  * other featured images: a generic description from the headline's story type and sector.

Dry run by default: prints the plan and logs it. Writes only with --execute, at most 1 per second.
Every planned / applied change is appended to data/alt_backfill_log.jsonl.

    python tools/backfill_alt_text.py               # dry run
    python tools/backfill_alt_text.py --execute     # apply (needs approval)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LOG_FILE = ROOT / "data" / "alt_backfill_log.jsonl"
THROTTLE_SECONDS = 1.0


def _wp():
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    return WP_URL.rstrip("/"), get_auth_header


def http_get_json(url: str) -> Any:
    _, auth = _wp()
    req = urllib.request.Request(url, headers={**auth(), "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def recent_posts(days: int, get: Callable[[str], Any], base: str) -> List[Dict]:
    after = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    posts, page = [], 1
    while True:
        q = urllib.parse.urlencode({"after": after, "per_page": 100, "page": page, "status": "publish",
                                    "_fields": "id,title,featured_media,date"})
        try:
            batch = get(f"{base}/wp-json/wp/v2/posts?{q}")
        except Exception as e:
            if page > 1:            # WordPress answers 400 past the last page
                break
            raise
        if not batch:
            break
        posts += batch
        if len(batch) < 100:
            break
        page += 1
    return posts


def _history_by_slug(history: Dict) -> Dict[str, Dict]:
    return {it.get("slug", ""): it for it in history.get("items", []) if it.get("slug")}


def _slug_from_url(url: str) -> str:
    stem = Path(urllib.parse.urlparse(url or "").path).stem
    stem = re.sub(r"-\d+x\d+$", "", stem)            # WP size suffix
    stem = re.sub(r"-scaled$|-\d+$", "", stem)        # WP scaled / duplicate suffix
    return re.sub(r"-scene$", "", stem)


def alt_for(title: str, media: Dict, history_by_slug: Dict[str, Dict]) -> str:
    from media.scene_image_engine import classify_story, describe_image, detect_sector
    item = history_by_slug.get(_slug_from_url(media.get("source_url", "")))
    if item:
        combo = {k: item.get(k) for k in ("story", "sector", "product_hint")}
        return describe_image(combo, item.get("hint_sector"))
    return describe_image({"story": classify_story(title), "sector": detect_sector(title)})


def plan(days: int = 30, get: Callable[[str], Any] = None, base: Optional[str] = None,
         history: Optional[Dict] = None) -> List[Dict]:
    """[{post_id, media_id, title, alt}] for featured media with EMPTY alt text."""
    if get is None or base is None:
        b, _ = _wp()
        base, get = base or b, get or http_get_json
    if history is None:
        from media.scene_image_engine import _load_history
        history = _load_history()
    by_slug = _history_by_slug(history)
    out, seen = [], set()
    for post in recent_posts(days, get, base):
        mid = post.get("featured_media")
        if not mid or mid in seen:
            continue
        seen.add(mid)
        try:
            media = get(f"{base}/wp-json/wp/v2/media/{int(mid)}?_fields=id,alt_text,source_url")
        except Exception as e:
            print(f"[SKIP] media {mid}: {type(e).__name__}")
            continue
        if (media.get("alt_text") or "").strip():
            continue
        title = html.unescape((post.get("title") or {}).get("rendered", "")).strip()
        out.append({"post_id": post.get("id"), "media_id": mid, "title": title,
                    "alt": alt_for(title, media, by_slug)})
    return out


def _log(entry: Dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run(execute: bool = False, days: int = 30, items: Optional[Iterable[Dict]] = None,
        update: Optional[Callable[..., bool]] = None, sleep: Callable[[float], None] = time.sleep) -> List[Dict]:
    items = list(items if items is not None else plan(days))
    if update is None:
        from publisher.wp_client import update_media_meta as update
    mode = "execute" if execute else "dry_run"
    results = []
    for i, it in enumerate(items):
        ok = None
        if execute:
            if i:
                sleep(THROTTLE_SECONDS)
            ok = bool(update(it["media_id"], alt_text=it["alt"]))     # alt text only; caption untouched
        entry = {"at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"), "mode": mode,
                 "post_id": it["post_id"], "media_id": it["media_id"], "alt": it["alt"], "ok": ok}
        _log(entry)
        results.append(entry)
        print(f"[{mode.upper()}] post {it['post_id']} media {it['media_id']}: {it['alt']}"
              + ("" if ok is None else f"  -> {'OK' if ok else 'FAILED'}"))
    print(f"{len(results)} featured image(s) with empty alt text "
          f"{'updated' if execute else 'would be updated (dry run; pass --execute to apply)'}.")
    return results


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--execute", action="store_true", help="apply the changes (default: dry run)")
    ap.add_argument("--days", type=int, default=30, help="look back this many days (default 30)")
    args = ap.parse_args(argv)
    run(execute=args.execute, days=args.days)
    return 0


if __name__ == "__main__":
    sys.exit(main())
