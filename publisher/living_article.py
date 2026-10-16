"""
Living Article Manager: Maintains ONE canonical article per IPO lifecycle,
updating it in-place over time (Price Band -> Subscription -> Allotment -> Listing)
rather than creating fragmented, thin, duplicate posts that harm search indexing.
"""
from __future__ import annotations

import datetime as _dt
import html as _html
import json
import os
import re
import sqlite3
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_FILE = DATA_DIR / "published.db"
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))

IPO_LIFECYCLE_WORDS = re.compile(
    r"\b(price band|ipo opens?|bidding opens?|subscription status|subscribed \d|day [1-3] subscription|"
    r"allotment status|allotment out|basis of allotment|listing date|lists at|debuts at|listing day)\b",
    re.I
)


def _wp():
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    return WP_URL.rstrip("/"), get_auth_header


def find_canonical_ipo_post(entity: str, max_days: int = 30) -> Optional[Dict]:
    """Finds the most recent published article for an entity within the last `max_days`."""
    if not entity or len(entity.strip()) < 3:
        return None
    entity_clean = entity.strip().lower()
    
    # 1. Query published.db
    if DB_FILE.exists():
        try:
            con = sqlite3.connect(DB_FILE)
            con.row_factory = sqlite3.Row
            cutoff = (_dt.datetime.now(IST) - _dt.timedelta(days=max_days)).isoformat()
            cur = con.cursor()
            cur.execute(
                """
                SELECT wp_post_id, title, source_url, published_at
                FROM published_articles
                WHERE published_at >= ?
                ORDER BY id DESC
                """,
                (cutoff,)
            )
            rows = cur.fetchall()
            con.close()
            from content.dedup import is_entity_match, extract_entity_from_title
            for r in rows:
                t = r["title"] or ""
                post_entity = extract_entity_from_title(t)
                if post_entity and is_entity_match(entity_clean, post_entity):
                    return {
                        "id": r["wp_post_id"],
                        "title": r["title"],
                        "url": r["source_url"],
                        "published_at": r["published_at"],
                    }
        except Exception as e:
            print(f"[LIVING-ARTICLE] DB query error: {e}")

    # 2. Fallback to WordPress REST API
    try:
        base, get_auth = _wp()
        params = urllib.parse.urlencode({
            "search": entity[:30],
            "per_page": 5,
            "_fields": "id,title,link,date",
        })
        url = f"{base}/wp-json/wp/v2/posts?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-Bot", **get_auth()})
        with urllib.request.urlopen(req, timeout=10) as resp:
            posts = json.loads(resp.read().decode("utf-8"))
        from content.dedup import is_entity_match, extract_entity_from_title
        for p in posts:
            raw_title = _html.unescape(p.get("title", {}).get("rendered", ""))
            post_entity = extract_entity_from_title(raw_title)
            if post_entity and is_entity_match(entity_clean, post_entity):
                return {
                    "id": p["id"],
                    "title": raw_title,
                    "url": p.get("link", ""),
                    "published_at": p.get("date", ""),
                }
    except Exception as e:
        print(f"[LIVING-ARTICLE] WP API search error: {e}")

    return None


def is_lifecycle_update(title: str, summary: str = "") -> bool:
    """Checks if the story is an incremental update of an ongoing IPO."""
    text = f"{title} {summary}"
    return bool(IPO_LIFECYCLE_WORDS.search(text))


def build_living_article_update(existing_html: str, new_update_text: str,
                                update_time: Optional[_dt.datetime] = None) -> str:
    """Injects a timestamped live update box at the top of the existing article."""
    now = update_time or _dt.datetime.now(IST)
    time_str = now.strftime("%d %b %Y, %I:%M %p")
    
    update_box = (
        f'<div class="ipob-live-update-box" style="border-left:4px solid #0284c7; '
        f'background:rgba(2,132,199,0.06); padding:14px 18px; border-radius:6px; margin:18px 0 24px 0;">\n'
        f'  <p style="margin:0 0 6px 0; font-size:0.82rem; font-weight:700; text-transform:uppercase; '
        f'color:#0284c7; letter-spacing:0.05em;">📢 Live Update &bull; {time_str} IST</p>\n'
        f'  <div style="font-size:0.94rem; line-height:1.65;">{new_update_text}</div>\n'
        f'</div>\n'
    )
    
    # Prepend after first paragraph if possible, or right at the top
    first_p_end = existing_html.find("</p>")
    if first_p_end != -1:
        insert_pos = first_p_end + 4
        return existing_html[:insert_pos] + "\n\n" + update_box + existing_html[insert_pos:]
    return update_box + "\n" + existing_html


def update_living_post(post_id: int, updated_content: str,
                       updated_title: Optional[str] = None) -> bool:
    """Updates the published post in WordPress via REST API and pings IndexNow."""
    try:
        base, get_auth = _wp()
        payload: Dict[str, Any] = {"content": updated_content}
        if updated_title:
            payload["title"] = updated_title

        data = json.dumps(payload).encode("utf-8")
        url = f"{base}/wp-json/wp/v2/posts/{post_id}"
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json", "User-Agent": "IPOBulletin-Bot", **get_auth()},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status in (200, 201):
                res_data = json.loads(resp.read().decode("utf-8"))
                permalink = res_data.get("link", "")
                print(f"[LIVING-ARTICLE] Successfully updated post #{post_id}: {permalink}")
                
                # Notify IndexNow
                try:
                    from research.ipo_calendar_updater import submit_to_indexnow
                    if permalink:
                        submit_to_indexnow([permalink])
                except Exception:
                    pass
                return True
    except Exception as e:
        print(f"[LIVING-ARTICLE] Failed to update post #{post_id}: {e}")
    return False


def get_post_content(post_id: int) -> Optional[str]:
    """Retrieves the current content of a WordPress post via REST API."""
    try:
        base, get_auth = _wp()
        url = f"{base}/wp-json/wp/v2/posts/{post_id}?_fields=id,content"
        req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-Bot", **get_auth()})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            content = data.get("content", {})
            return content.get("raw") or content.get("rendered") or ""
    except Exception as e:
        print(f"[LIVING-ARTICLE] Could not fetch post #{post_id} content: {e}")
        return None
