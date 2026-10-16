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
    """Finds the most recent published article for an entity within `max_days`
    using canonical entity slug and hub mapping to avoid name collisions."""
    if not entity or len(entity.strip()) < 3:
        return None
    entity_clean = entity.strip().lower()

    # Resolve canonical entity slug base
    try:
        from research.entity_terms import hub_slug, clean_company
        target_slug = hub_slug(clean_company(entity_clean))
    except Exception:
        target_slug = re.sub(r"[^a-z0-9]+", "-", entity_clean).strip("-")

    # 1. Query published.db using canonical entity slug and title entity match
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
                url = r["source_url"] or ""
                # Check url slug match or entity match
                if target_slug and target_slug in url.lower():
                    return {
                        "id": r["wp_post_id"],
                        "title": r["title"],
                        "url": r["source_url"],
                        "published_at": r["published_at"],
                    }
                post_entity = extract_entity_from_title(t)
                if post_entity:
                    try:
                        from research.entity_terms import hub_slug, clean_company
                        p_slug = hub_slug(clean_company(post_entity))
                        if p_slug == target_slug:
                            return {
                                "id": r["wp_post_id"],
                                "title": r["title"],
                                "url": r["source_url"],
                                "published_at": r["published_at"],
                            }
                    except Exception:
                        pass
                    if is_entity_match(entity_clean, post_entity):
                        return {
                            "id": r["wp_post_id"],
                            "title": r["title"],
                            "url": r["source_url"],
                            "published_at": r["published_at"],
                        }
        except Exception as e:
            print(f"[LIVING-ARTICLE] DB query error: {e}")

    # 2. Fallback to WordPress REST API by slug / canonical entity match
    try:
        base, get_auth = _wp()
        # Query WP by exact slug first to eliminate text search collisions
        slug_query = f"{target_slug}-ipo"
        url = f"{base}/wp-json/wp/v2/posts?slug={urllib.parse.quote(slug_query)}&_fields=id,title,link,date,slug"
        req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-Bot", **get_auth()})
        with urllib.request.urlopen(req, timeout=10) as resp:
            posts = json.loads(resp.read().decode("utf-8"))
        if posts:
            p = posts[0]
            return {
                "id": p["id"],
                "title": _html.unescape(p.get("title", {}).get("rendered", "")),
                "url": p.get("link", ""),
                "published_at": p.get("date", ""),
            }

        # Otherwise query recent posts and match strictly by canonical slug
        url = f"{base}/wp-json/wp/v2/posts?per_page=10&_fields=id,title,link,date,slug"
        req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-Bot", **get_auth()})
        with urllib.request.urlopen(req, timeout=10) as resp:
            posts = json.loads(resp.read().decode("utf-8"))
        from content.dedup import is_entity_match, extract_entity_from_title
        for p in posts:
            p_slug = p.get("slug", "")
            if target_slug and target_slug in p_slug:
                return {
                    "id": p["id"],
                    "title": _html.unescape(p.get("title", {}).get("rendered", "")),
                    "url": p.get("link", ""),
                    "published_at": p.get("date", ""),
                }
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
    """
    Injects a timestamped live update box below the Key Facts box (or after intro paragraph)
    using semantic CSS classes (.ipob-update, .ipob-whatchanged) without inline styles.
    Timelines are ordered newest first.
    """
    now = update_time or _dt.datetime.now(IST)
    time_str = now.strftime("%d %b %Y, %I:%M %p")

    # Semantic HTML using theme/plugin classes; NO inline styles per Claude instruction
    update_item = (
        f'<div class="ipob-update ipob-whatchanged">\n'
        f'  <div class="ipob-update-header">\n'
        f'    <span class="ipob-update-badge">Live Update</span>\n'
        f'    <time class="ipob-update-time">{time_str} IST</time>\n'
        f'  </div>\n'
        f'  <div class="ipob-update-body">{new_update_text}</div>\n'
        f'</div>'
    )

    # 1. If an existing update container exists, place the new update at top (newest first)
    if '<div class="ipob-update-timeline">' in existing_html:
        return existing_html.replace(
            '<div class="ipob-update-timeline">',
            f'<div class="ipob-update-timeline">\n{update_item}\n',
            1
        )

    wrapped_timeline = (
        f'<div class="ipob-update-timeline" aria-label="Article update history">\n'
        f'{update_item}\n'
        f'</div>'
    )

    # 2. Check for Key Facts container to place the update timeline BELOW it
    key_facts_patterns = [
        re.compile(r'(<div[^>]*class=["\'][^"\']*(?:key-facts|ipob-facts|ipob-key-facts)[^"\']*["\'][^>]*>[\s\S]*?</div>)', re.I),
        re.compile(r'(<table[^>]*class=["\'][^"\']*(?:key-facts|ipob-facts)[^"\']*["\'][^>]*>[\s\S]*?</table>)', re.I),
    ]
    for pat in key_facts_patterns:
        m = pat.search(existing_html)
        if m:
            insert_pos = m.end()
            return existing_html[:insert_pos] + "\n\n" + wrapped_timeline + "\n\n" + existing_html[insert_pos:]

    # 3. Otherwise insert after the first paragraph
    first_p_end = existing_html.find("</p>")
    if first_p_end != -1:
        insert_pos = first_p_end + 4
        return existing_html[:insert_pos] + "\n\n" + wrapped_timeline + "\n\n" + existing_html[insert_pos:]

    return wrapped_timeline + "\n\n" + existing_html


def update_living_post(post_id: int, updated_content: str,
                       updated_title: Optional[str] = None,
                       facts_changed: bool = False) -> bool:
    """
    Updates the published post in WordPress via REST API.
    dateModified and IndexNow ping are only touched when facts actually change (facts_changed=True)
    to prevent search engines from flagging fake freshness.
    """
    try:
        base, get_auth = _wp()
        payload: Dict[str, Any] = {"content": updated_content}
        if updated_title:
            payload["title"] = updated_title
        if facts_changed:
            now_iso = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
            payload["date_gmt"] = now_iso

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
                print(f"[LIVING-ARTICLE] Successfully updated post #{post_id} (facts_changed={facts_changed}): {permalink}")

                # Notify IndexNow ONLY when facts actually changed
                if facts_changed and permalink:
                    try:
                        from research.ipo_calendar_updater import submit_to_indexnow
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
