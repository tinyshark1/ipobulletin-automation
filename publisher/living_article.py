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


def substantive_word_count(html_str: str) -> int:
    """Strips HTML tags and whitespace, returning the substantive word count."""
    if not html_str:
        return 0
    clean = re.sub(r"<[^>]+>", " ", html_str)
    clean = _html.unescape(clean)
    words = [w for w in clean.split() if len(w) > 1 or w.isalnum()]
    return len(words)


def log_living_article_update(
    post_id: int,
    what_changed: str,
    old_facts: str = "",
    new_facts: str = "",
    skipped: bool = False,
    reason: str = "",
    now: Optional[_dt.datetime] = None
) -> None:
    """
    Logs living article updates:
    - Appends entry to data/living_update_log.jsonl
    - Appends 48h tracking record to h-a-exchange/antigravity-notes/DAILY_<date>.md
    """
    t = (now or _dt.datetime.now(IST)).astimezone(IST)
    entry = {
        "timestamp": t.isoformat(),
        "post_id": post_id,
        "what_changed": what_changed,
        "old_facts": old_facts,
        "new_facts": new_facts,
        "skipped": skipped,
        "reason": reason,
    }
    # 1. JSONL log
    try:
        log_path = DATA_DIR / "living_update_log.jsonl"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[LIVING-ARTICLE] Could not write living update log: {e}")

    # 2. Daily note log
    try:
        today_str = t.strftime("%Y-%m-%d")
        daily_path = ROOT / "h-a-exchange" / "antigravity-notes" / f"DAILY_{today_str}.md"
        status_label = "BLOCKED" if skipped else "UPDATED"
        line = f"- [LIVING {status_label}] Post #{post_id} at {t.strftime('%H:%M')} IST: {what_changed} | Old: '{old_facts}' -> New: '{new_facts}'"
        if skipped and reason:
            line += f" ({reason})"
        if daily_path.exists():
            text = daily_path.read_text(encoding="utf-8")
            header = "\n### Living Article In-Place Updates (48h Log)\n"
            if header.strip() not in text:
                text += header
            text += line + "\n"
            daily_path.write_text(text, encoding="utf-8")
    except Exception as e:
        print(f"[LIVING-ARTICLE] Could not append to DAILY: {e}")


def update_living_post(
    post_id: int,
    updated_content: str,
    updated_title: Optional[str] = None,
    facts_changed: bool = False,
    existing_content: Optional[str] = None,
    what_changed: str = "In-place lifecycle update",
    old_facts: str = "",
    new_facts: str = ""
) -> bool:
    """
    Updates the published post in WordPress via REST API.
    Safety Guard (Claude Orders 17 Oct):
    - If updated_content drops >20% of existing substantive text length, skip update and log safety block.
    - Logs every in-place update (post ID, what changed, old vs new key facts) to DAILY and JSONL.
    """
    # 1. Text reduction safety guard (first 48h safety)
    if existing_content is None:
        existing_content = get_post_content(post_id)

    if existing_content:
        old_words = substantive_word_count(existing_content)
        new_words = substantive_word_count(updated_content)
        if old_words > 0 and new_words < old_words * 0.8:
            drop_pct = round((old_words - new_words) / old_words * 100, 1)
            reason = f"Safety block: text dropped {drop_pct}% (>20%) from {old_words} to {new_words} words"
            print(f"[LIVING-ARTICLE] {reason} for post #{post_id}. Skipping update.")
            log_living_article_update(
                post_id=post_id,
                what_changed=what_changed,
                old_facts=f"{old_words} words ({old_facts or 'prior text'})",
                new_facts=f"{new_words} words ({new_facts or 'abbreviated text'})",
                skipped=True,
                reason=reason
            )
            return False

    # 2. REST API update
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

                # Log successful update to DAILY & JSONL
                log_living_article_update(
                    post_id=post_id,
                    what_changed=what_changed,
                    old_facts=old_facts,
                    new_facts=new_facts,
                    skipped=False
                )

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


def _was_recently_updated(post_id: int, now_ist: _dt.datetime, min_hours: float = 2.0) -> bool:
    """Checks data/living_update_log.jsonl to avoid updating the same post within min_hours."""
    log_path = DATA_DIR / "living_update_log.jsonl"
    if not log_path.exists():
        return False
    try:
        for line in reversed(log_path.read_text(encoding="utf-8").splitlines()):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("post_id") == post_id and not row.get("skipped"):
                at_str = row.get("at", "")
                if at_str:
                    t = _dt.datetime.fromisoformat(at_str[:19]).replace(tzinfo=IST)
                    if (now_ist - t).total_seconds() < min_hours * 3600:
                        return True
    except Exception:
        pass
    return False


def build_lifecycle_update_html(
    entity: str,
    milestone: str,
    reason: str,
    issue: Optional[Dict[str, Any]] = None,
    now_ist: Optional[_dt.datetime] = None
) -> str:
    """Constructs a clean HTML section highlighting the live milestone update for the canonical post."""
    now_ist = (now_ist or _dt.datetime.now(IST)).astimezone(IST)
    now_str = now_ist.strftime("%d %b %Y, %H:%M")
    milestone_title = milestone.replace("-", " ").title()
    extra_parts = []
    if issue:
        if issue.get("priceBand") or issue.get("price"):
            extra_parts.append(f"Price Band: ₹{issue.get('priceBand') or issue.get('price')}")
        if issue.get("issueSize"):
            extra_parts.append(f"Issue Size: ₹{issue.get('issueSize')} Cr")
        if issue.get("gmp"):
            extra_parts.append(f"Unofficial GMP: ₹{issue.get('gmp')}")

    extra_str = f"<p><em>{' | '.join(extra_parts)}</em></p>" if extra_parts else ""

    return (
        f'<div class="ipob-lifecycle-update" style="border-left: 4px solid #0284c7; padding: 14px 18px; margin: 20px 0; background: rgba(2, 132, 199, 0.05); border-radius: 4px;">\n'
        f'<h3>Live IPO Lifecycle Update ({milestone_title}) – {now_str} IST</h3>\n'
        f'<p><strong>Current Milestone:</strong> {reason}.</p>\n'
        f'{extra_str}\n'
        f'<p><em>This canonical coverage updates in-place throughout the issue lifecycle as exchange milestones occur.</em></p>\n'
        f'</div>\n'
    )


def find_active_ipo_due_for_update(
    now_dt: Optional[_dt.datetime] = None,
    calendar_data: Optional[List[Dict[str, Any]]] = None
) -> Optional[Dict[str, Any]]:
    """
    Finds an active IPO from the exchange feed or calendar with a milestone today
    (opening, closing, allotment, listing, or actively open for bidding) that has an existing
    canonical living post in WordPress. Returns the target metadata or None.
    """
    from research import live_tracker_data as LT
    now_ist = (now_dt or _dt.datetime.now(IST)).astimezone(IST)
    today = now_ist.date()

    issues = calendar_data
    if issues is None:
        try:
            from research.ipo_calendar_updater import get_exchange_data
            issues = get_exchange_data()
        except Exception:
            issues = []
    if not issues:
        try:
            ipos, _, _ = LT.exchange_feed(LT.http_get_json)
            issues = ipos
        except Exception:
            issues = []

    if not issues:
        return None

    for item in issues:
        open_d = LT.parse_date(item.get("issueStartDate") or item.get("startDate") or item.get("open_date"))
        close_d = LT.parse_date(item.get("issueEndDate") or item.get("endDate") or item.get("close_date"))
        list_d = LT.parse_date(item.get("listingDate") or item.get("listing_date"))
        allot_d = LT.parse_date(item.get("allotmentDate") or item.get("allotment_date") or item.get("regDate"))
        name = item.get("companyName") or item.get("name") or item.get("company") or ""
        if not name or len(name.strip()) < 3:
            continue

        milestone = None
        desc = ""
        if list_d and list_d == today:
            milestone = "listing-day"
            desc = f"Listing debut today ({list_d.strftime('%d %b %Y')})"
        elif allot_d and allot_d == today:
            milestone = "allotment-day"
            desc = f"Allotment status finalized today ({allot_d.strftime('%d %b %Y')})"
        elif close_d and close_d == today:
            milestone = "closing-day"
            desc = f"Issue closes today ({close_d.strftime('%d %b %Y')}) - final subscription numbers"
        elif open_d and open_d == today:
            milestone = "opening-day"
            desc = f"Issue opens for bidding today ({open_d.strftime('%d %b %Y')})"
        elif open_d and close_d and open_d <= today <= close_d:
            milestone = "subscription-update"
            desc = f"Active issue open for subscription ({open_d.strftime('%d %b')} – {close_d.strftime('%d %b %Y')})"
        elif close_d and close_d < today and (not list_d or today <= list_d):
            milestone = "awaiting-listing"
            desc = "Issue closed, awaiting allotment and listing"

        if not milestone:
            continue

        canonical = find_canonical_ipo_post(name, max_days=35)
        if not canonical or not canonical.get("id"):
            continue

        wp_id = canonical["id"]
        if _was_recently_updated(wp_id, now_ist, min_hours=2.0):
            continue

        return {
            "entity": name,
            "canonical": canonical,
            "milestone": milestone,
            "reason": desc,
            "issue": item,
        }

    return None


def refresh_active_ipo_living_article(
    now_dt: Optional[_dt.datetime] = None,
    calendar_data: Optional[List[Dict[str, Any]]] = None,
    content_getter: Optional[Any] = None,
    post_updater: Optional[Any] = None
) -> Optional[Dict[str, Any]]:
    """
    Performs a living-article update on an active IPO milestone.
    Used during 'update' slots or when swapping an empty 'new' slot.
    Returns update summary dict on success, or None if no update was due or executed.
    """
    target = find_active_ipo_due_for_update(now_dt, calendar_data)
    if not target:
        return None

    wp_id = target["canonical"]["id"]
    getter = content_getter or get_post_content
    existing_content = getter(wp_id)
    if not existing_content:
        print(f"[LIVING-ARTICLE] Could not retrieve existing content for post #{wp_id}. Skipping.")
        return None

    now_ist = (now_dt or _dt.datetime.now(IST)).astimezone(IST)
    update_block = build_lifecycle_update_html(
        target["entity"], target["milestone"], target["reason"], target.get("issue"), now_ist
    )
    merged_content = build_living_article_update(existing_content, update_block)

    updater = post_updater or update_living_post
    ok = updater(
        post_id=wp_id,
        updated_content=merged_content,
        facts_changed=True,
        existing_content=existing_content,
        what_changed=target["reason"],
        old_facts="Prior lifecycle milestone",
        new_facts=target["reason"],
    )

    if ok:
        return {
            "id": wp_id,
            "title": target["canonical"]["title"],
            "url": target["canonical"].get("url", ""),
            "entity": target["entity"],
            "milestone": target["milestone"],
            "reason": target["reason"],
        }
    return None

