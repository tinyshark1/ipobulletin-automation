"""
Regenerate featured scene images that show the wrong industry (the 1-2 Oct 2026 "car factory" bug).

For published posts of the last N hours (default 48) whose featured image is an AI scene with a product hint
(data/scene_history.json), the hint is recomputed with the fixed media/product_hint.py. When the industry
differs (e.g. "automobile" for a fintech IPO) or the fixed relevance gate would use a neutral scene, a new
scene image is generated and set as the post's featured image. Posts given with --post-ids are always redone.

Only the featured image changes: posts are never edited otherwise, nothing is deleted (the old image stays in
the Media Library). Every planned / applied change is appended to data/image_regen_log.jsonl. Image spend goes
through the scene engine's monthly budget ($20) and daily cap like any other image.

    python tools/regenerate_scene_images.py                          # dry run: report only
    python tools/regenerate_scene_images.py --execute                # apply (owner approved)
    python tools/regenerate_scene_images.py --post-ids 4574,4560 --execute
    python tools/regenerate_scene_images.py --generic-scenes --hours 336     # 9 Oct owner rule, last 14 days

--generic-scenes (owner rule, 9 Oct 2026: the thumbnail shows what the company does): company stories whose
featured image is a neutral / generic scene (no product or service hero, e.g. #4991 Blue Origin's smartphone IPO
screen) are listed, and in execute mode regenerated with the company profile, the story cue and the label.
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
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.backfill_alt_text import _slug_from_url, http_get_json  # noqa: E402

LOG_FILE = ROOT / "data" / "image_regen_log.jsonl"
THROTTLE_SECONDS = 2.0
MAX_PER_RUN = 20
FORCED_STATUSES = "publish,draft,pending,future,private"
# The bug's signature: CSS "auto" read as the car industry. Other recorded sectors mostly came from the LLM hint,
# which this tool runs without, so "no confident industry" alone does not make them wrong (e.g. servers for an
# IT company); only these are redone to a neutral scene without being requested.
BUG_SECTORS = {"automobile"}


def _wp():
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    return WP_URL.rstrip("/"), get_auth_header


def recent_posts(hours: int, get: Callable[[str], Any], base: str, post_ids: List[int]) -> List[Dict]:
    fields = "id,title,content,featured_media,date,link"
    if post_ids:
        q = urllib.parse.urlencode({"include": ",".join(map(str, post_ids)), "per_page": 100, "_fields": fields,
                                    "status": FORCED_STATUSES})       # drafts too (e.g. "needs review" posts)
        forced = get(f"{base}/wp-json/wp/v2/posts?{q}") or []
    else:
        forced = []
    after = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
    q = urllib.parse.urlencode({"after": after, "per_page": 100, "status": "publish", "_fields": fields})
    recent = get(f"{base}/wp-json/wp/v2/posts?{q}") or []
    seen, out = set(), []
    for p in forced + recent:
        if p.get("id") not in seen:
            seen.add(p.get("id"))
            out.append(p)
    return out


def match_key(text: str) -> str:
    """History <-> image matching key. Image files keep only the first 70 characters of the slug
    ("<slug[:70]>-scene.jpg") while the history keeps the full slug, so compare a normalised prefix."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())[:40]


def _title(post: Dict) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", (post.get("title") or {}).get("rendered", ""))).strip()


def plan(hours: int = 48, post_ids: Optional[List[int]] = None, get: Callable[[str], Any] = None,
         base: Optional[str] = None, history: Optional[Dict] = None, generic: bool = False) -> List[Dict]:
    """[{post_id, title, media_id, old_scene, old_sector, new_sector, new_scene, reason}] for posts to redo."""
    from media.product_hint import get_product_hint, is_company
    from research.verifier import extract_entity_name
    post_ids = post_ids or []
    if get is None or base is None:
        b, _ = _wp()
        base, get = base or b, get or http_get_json
    if history is None:
        from media.scene_image_engine import _load_history
        history = _load_history()
    by_key: Dict[str, Dict] = {}
    for it in history.get("items", []):            # later entries win (the image currently in use)
        if it.get("slug"):
            by_key[match_key(it["slug"])] = it
    out, unmatched = [], 0
    for post in recent_posts(hours, get, base, post_ids):
        mid = post.get("featured_media")
        title = _title(post)
        item = None
        if mid:
            try:
                media = get(f"{base}/wp-json/wp/v2/media/{int(mid)}?_fields=id,source_url")
                item = by_key.get(match_key(_slug_from_url(media.get("source_url", ""))))
            except Exception as e:
                print(f"[SKIP] media {mid}: {type(e).__name__}")
        forced = post.get("id") in post_ids
        unmatched += 0 if item else 1
        if generic and not forced:
            company = extract_entity_name(title) or ""
            if item and not item.get("product_hint") and is_company(company):
                out.append({
                    "post_id": post.get("id"), "title": title, "link": post.get("link"), "media_id": mid,
                    "old_scene": item.get("scene_id") or "(generic scene)", "old_sector": item.get("hint_sector"),
                    "new_sector": None, "new_scene": "company profile: product / service + story cue + label",
                    "reason": "generic scene for a company story", "company": company,
                    "slug": item.get("slug") or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60],
                })
            continue
        if not forced and not (item and item.get("product_hint")):
            continue                                    # not a product scene: nothing the bug could have caused
        company = extract_entity_name(title) or ""
        body = (post.get("content") or {}).get("rendered", "")
        new = (get_product_hint(title, body, company, llm_caller=lambda p: (None, 0, 0))
               if is_company(company) else {"sector": None, "phrase": None})
        old_sector = (item or {}).get("hint_sector")
        if not forced and new.get("sector") == old_sector:
            continue                                    # the fixed logic agrees with the current image
        if not forced and not new.get("sector") and old_sector not in BUG_SECTORS:
            continue                                    # no keyword evidence either way: keep the current image
        out.append({
            "post_id": post.get("id"), "title": title, "link": post.get("link"), "media_id": mid,
            "old_scene": (item or {}).get("product_hint") or (item or {}).get("scene_id") or "(not a recorded scene)",
            "old_sector": old_sector, "new_sector": new.get("sector"),
            "new_scene": new.get("phrase") or "neutral finance / IPO scene",
            "reason": "requested" if forced else ("wrong industry" if new.get("sector") else "no confident industry"),
            "company": company, "slug": (item or {}).get("slug") or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60],
        })
    print(f"[REGEN] {unmatched} recent post(s) have a featured image that is not a recorded AI scene (left as is)")
    return out


def _log(entry: Dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"), **entry}) + "\n")


def set_featured(post_id: int, media_id: int) -> bool:
    base, auth = _wp()
    req = urllib.request.Request(f"{base}/wp-json/wp/v2/posts/{int(post_id)}",
                                 data=json.dumps({"featured_media": int(media_id)}).encode(),
                                 headers={**auth(), "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(json.loads(r.read().decode("utf-8")).get("featured_media") or 0) == int(media_id)


def regenerate(row: Dict, get_body: Callable[[int], str], generate=None, upload=None, set_fm=None) -> Optional[Dict]:
    """New scene image -> upload -> set as featured image. Returns {"media_id", "url", "scene_id", "logo"} or None."""
    from media.scene_image_engine import generate_scene_image
    from publisher.wp_client import upload_media_asset
    generate, upload, set_fm = generate or generate_scene_image, upload or upload_media_asset, set_fm or set_featured
    scene = generate(row["title"], "", f"{row['slug'][:60]}-v2", company_name=row.get("company", ""),
                     article_text=get_body(row["post_id"]))
    if not scene or not scene.get("path"):
        return None
    up = upload(Path(scene["path"]), alt_text=scene.get("alt", ""), caption=scene.get("caption", ""))
    if not up or not up.get("id"):
        return None
    if not set_fm(row["post_id"], up["id"]):
        return None
    return {"media_id": up["id"], "url": up.get("url"), "scene_id": scene["combo"].get("scene_id"),
            "new_scene": scene["combo"].get("product_hint") or scene.get("alt", ""), "logo": bool(scene.get("logo"))}


def report(rows: List[Dict], done: Dict[int, Dict], execute: bool) -> str:
    lines = [f"## Featured-image regeneration ({'executed' if execute else 'dry run'})", "",
             f"{len(rows)} post(s) to redo.", "",
             "| Post | Title | Before (current scene) | After | Reason |", "|---:|---|---|---|---|"]
    for r in rows:
        after = done.get(r["post_id"], {}).get("new_scene") if execute else r["new_scene"]
        if execute and r["post_id"] not in done:
            after = "(not changed: generation or upload failed)"
        lines.append(f"| {r['post_id']} | {r['title'][:70]} | {r['old_scene'][:60]} | {(after or '')[:70]} | {r['reason']} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--hours", type=int, default=48)
    ap.add_argument("--post-ids", default="", help="comma-separated post IDs to redo regardless of the check")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--limit", type=int, default=MAX_PER_RUN)
    ap.add_argument("--generic-scenes", action="store_true",
                    help="company stories whose image is a neutral / generic scene (owner rule, 9 Oct)")
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv)
    if args.post_ids and not re.fullmatch(r"\d+(,\d+)*", args.post_ids):
        print("--post-ids must be numbers separated by commas")
        return 2
    ids = [int(x) for x in args.post_ids.split(",") if x]
    rows = (plan(args.hours, ids, generic=True) if args.generic_scenes else plan(args.hours, ids))[: max(0, args.limit)]
    print(f"[REGEN] {len(rows)} post(s) to redo ({'execute' if args.execute else 'dry run'})")
    done: Dict[int, Dict] = {}
    for r in rows:
        print(f"[REGEN] post {r['post_id']}: {r['old_sector'] or '-'} -> {r['new_sector'] or 'neutral'} ({r['reason']})")
        _log({"mode": "execute" if args.execute else "dry-run", **{k: r[k] for k in
              ("post_id", "title", "media_id", "old_scene", "old_sector", "new_sector", "new_scene", "reason")}})
        if not args.execute:
            continue
        base, _ = _wp()

        def body(pid):
            return (http_get_json(f"{base}/wp-json/wp/v2/posts/{pid}?_fields=content") or {}).get("content", {}).get("rendered", "")
        try:
            res = regenerate(r, body)
        except Exception as e:
            res = None
            print(f"[REGEN] post {r['post_id']}: failed ({type(e).__name__})")
        if res:
            done[r["post_id"]] = res
            _log({"mode": "applied", "post_id": r["post_id"], "old_media_id": r["media_id"], **res})
            print(f"[REGEN] post {r['post_id']}: featured image {r['media_id']} -> {res['media_id']} (old image kept)")
        time.sleep(THROTTLE_SECONDS)
    text = report(rows, done, args.execute)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
