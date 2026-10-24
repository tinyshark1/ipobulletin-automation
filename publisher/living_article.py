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


def _extract_top_box_range(html: str) -> Optional[Tuple[int, int]]:
    """Finds exact start and end char indices of <div class="ipob-update ipob-whatchanged"...></div>."""
    start_tag_match = re.search(r'<div\s+class=["\'][^"\']*ipob-whatchanged[^"\']*["\'][^>]*>', html, re.I)
    if not start_tag_match:
        return None
    start_pos = start_tag_match.start()
    pos = start_tag_match.end()
    depth = 1
    tag_pattern = re.compile(r'<\s*(/)?\s*div(?:\s+[^>]*)?>', re.I)
    for m in tag_pattern.finditer(html, pos):
        if m.group(1):
            depth -= 1
            if depth == 0:
                return (start_pos, m.end())
        else:
            depth += 1
    return None


def build_living_article_update(
    existing_html: str,
    new_update_text: str,
    update_time: Optional[_dt.datetime] = None,
    milestone: str = "update",
    milestone_line: Optional[str] = None
) -> str:
    """
    Injects a timestamped live update box below the Key Facts box (or after intro paragraph)
    using semantic CSS classes (.ipob-update, .ipob-whatchanged) without inline styles.
    One box per milestone, replaced in-place, not stacked.
    Dated timeline history maintains max 1 line per milestone per day.
    """
    now = update_time or _dt.datetime.now(IST)
    time_str = now.strftime("%d %b %Y, %I:%M %p")
    today_iso = now.date().isoformat()
    time_short = now.strftime("%d %b")

    new_box = (
        f'<div class="ipob-update ipob-whatchanged" data-milestone="{milestone}" data-day="{today_iso}">\n'
        f'  <div class="ipob-update-header">\n'
        f'    <span class="ipob-update-badge">Live Update</span>\n'
        f'    <time class="ipob-update-time">{time_str} IST</time>\n'
        f'  </div>\n'
        f'  <div class="ipob-update-body">\n{new_update_text}\n  </div>\n'
        f'</div>'
    )

    clean_line = milestone_line or f"{milestone.replace('-', ' ').title()} updated"
    clean_line = re.sub(rf"^{re.escape(time_short)}\s*:\s*", "", clean_line, flags=re.I).strip()
    new_history_item = f'<li class="ipob-timeline-item" data-milestone="{milestone}" data-day="{today_iso}"><time>{time_short}</time>: {clean_line}</li>'

    if '<div class="ipob-update-timeline"' in existing_html:
        box_range = _extract_top_box_range(existing_html)
        old_history_item = None
        old_ms = milestone
        old_day = today_iso
        if box_range:
            old_box = existing_html[box_range[0]:box_range[1]]
            m_body = re.search(r'<div class="ipob-update-body">([\s\S]*?)</div>', old_box, re.I)
            old_body = m_body.group(1).strip() if m_body else ""
            clean_old = re.sub(r'<[^>]+>', ' ', old_body).strip()
            clean_old = ' '.join(clean_old.split())
            if len(clean_old) > 140:
                clean_old = clean_old[:137] + "..."

            m_mstone = re.search(r'data-milestone=["\']([^"\']*)["\']', old_box)
            old_ms = m_mstone.group(1) if m_mstone else milestone
            m_day = re.search(r'data-day=["\']([^"\']*)["\']', old_box)
            old_day = m_day.group(1) if m_day else today_iso
            m_t = re.search(r'<time class="ipob-update-time">(\d{1,2}\s+[A-Za-z]{3})', old_box)
            old_t = m_t.group(1) if m_t else time_short

            hist_text = milestone_line or clean_old or f"{old_ms.replace('-', ' ').title()} updated"
            hist_text = re.sub(rf"^{re.escape(old_t)}\s*:\s*", "", hist_text, flags=re.I).strip()
            old_history_item = f'<li class="ipob-timeline-item" data-milestone="{old_ms}" data-day="{old_day}"><time>{old_t}</time>: {hist_text}</li>'

        hist_pattern = re.compile(r'<ul class="ipob-timeline-history"[^>]*>([\s\S]*?)</ul>', re.I)
        m_hist = hist_pattern.search(existing_html)

        if m_hist:
            hist_content = m_hist.group(1)
            if old_history_item:
                day_milestone_pat = re.compile(
                    rf'<li[^>]*data-milestone=["\']{re.escape(old_ms)}["\'][^>]*data-day=["\']{re.escape(old_day)}["\'][^>]*>[\s\S]*?</li>',
                    re.I
                )
                if day_milestone_pat.search(hist_content):
                    updated_hist = day_milestone_pat.sub(old_history_item, hist_content)
                else:
                    updated_hist = f"\n  {old_history_item}" + hist_content
            else:
                updated_hist = hist_content
            html_with_hist = existing_html[:m_hist.start(1)] + updated_hist + existing_html[m_hist.end(1):]
        else:
            hist_block = f'\n<ul class="ipob-timeline-history">\n  {old_history_item}\n</ul>\n' if old_history_item else ""
            if box_range:
                html_with_hist = existing_html[:box_range[1]] + hist_block + existing_html[box_range[1]:]
            else:
                html_with_hist = existing_html

        # Re-locate top box in html_with_hist and replace in-place
        box_range_new = _extract_top_box_range(html_with_hist)
        if box_range_new:
            return html_with_hist[:box_range_new[0]] + new_box + html_with_hist[box_range_new[1]:]
        else:
            return html_with_hist.replace(
                '<div class="ipob-update-timeline">',
                f'<div class="ipob-update-timeline">\n{new_box}\n',
                1
            )

    # 2. First update: wrap in timeline container
    wrapped_timeline = (
        f'<div class="ipob-update-timeline" aria-label="Article update history">\n'
        f'{new_box}\n'
        f'</div>'
    )

    # Place below Key Facts container if present
    key_facts_patterns = [
        re.compile(r'(<div[^>]*class=["\'][^"\']*(?:key-facts|ipob-facts|ipob-key-facts)[^"\']*["\'][^>]*>[\s\S]*?</div>)', re.I),
        re.compile(r'(<table[^>]*class=["\'][^"\']*(?:key-facts|ipob-facts)[^"\']*["\'][^>]*>[\s\S]*?</table>)', re.I),
    ]
    for pat in key_facts_patterns:
        m = pat.search(existing_html)
        if m:
            insert_pos = m.end()
            return existing_html[:insert_pos] + "\n\n" + wrapped_timeline + "\n\n" + existing_html[insert_pos:]

    # Otherwise insert after the first paragraph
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
    - Appends 48h tracking record to h-a-exchange/antigravity-notes/DAILY_<date>.md (real posts only, never tests)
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

    # 2. Daily note log (real posts only, never from test runs)
    if os.getenv("PYTEST_CURRENT_TEST") or post_id == 999:
        return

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


_BLOCKED_LOG = ROOT / "n18" / "LIVING_BLOCKED.md"


def _living_blocked_today(post_id: int) -> bool:
    """True if this post was blocked by the safety guard earlier today (IST)."""
    if not _BLOCKED_LOG.exists():
        return False
    today = _dt.datetime.now(IST).strftime("%Y-%m-%d")
    try:
        for line in _BLOCKED_LOG.read_text(encoding="utf-8").splitlines():
            if f"post_id={post_id}" in line and f"date={today}" in line:
                return True
    except OSError:
        pass
    return False


def _log_living_blocked(post_id: int, old_words: int, new_words: int, reason: str) -> None:
    """Append a once-per-day safety-block entry to n18/LIVING_BLOCKED.md."""
    try:
        _BLOCKED_LOG.parent.mkdir(parents=True, exist_ok=True)
        now = _dt.datetime.now(IST)
        header = "# Living Article Safety Blocks (N18 Stage 5)\n\n"
        mode = "a" if _BLOCKED_LOG.exists() else "w"
        with _BLOCKED_LOG.open(mode, encoding="utf-8") as f:
            if mode == "w":
                f.write(header)
            f.write(f"- date={now.strftime('%Y-%m-%d')} time={now.strftime('%H:%M')} "
                    f"post_id={post_id} old_words={old_words} new_words={new_words} reason={reason}\n")
    except Exception as e:
        print(f"[LIVING-ARTICLE] Could not write LIVING_BLOCKED.md: {e}")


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
            # N18 Stage 5: log once per day, stop retrying until the draft changes
            if _living_blocked_today(post_id):
                print(f"[LIVING-ARTICLE] Post #{post_id} already blocked today ({old_words} -> {new_words} words); not retrying until draft changes.")
                return False
            drop_pct = round((old_words - new_words) / old_words * 100, 1)
            reason = f"Safety block: text dropped {drop_pct}% (>20%) from {old_words} to {new_words} words"
            print(f"[LIVING-ARTICLE] {reason} for post #{post_id}. Skipping update.")
            _log_living_blocked(post_id, old_words, new_words, reason)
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
        # Item 27 / ORDERS_2330: Never overwrite 'date' or 'date_gmt'.
        # WordPress automatically updates 'post_modified' and 'post_modified_gmt'.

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
                        from seo.indexnow_client import submit_to_indexnow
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
                at_str = row.get("timestamp") or row.get("at", "")
                if at_str:
                    t = _dt.datetime.fromisoformat(at_str[:19]).replace(tzinfo=IST)
                    if (now_ist - t).total_seconds() < min_hours * 3600:
                        return True
    except Exception:
        pass
    return False


def fmt_inr(val: Any) -> str:
    """Formats value with ₹ symbol, avoiding duplicate ₹ prefixes or double currency symbols."""
    if val is None:
        return ""
    s = str(val).strip()
    if not s:
        return ""
    s = re.sub(r"^(?:₹|rs\.?|inr|\s)+", "", s, flags=re.I).strip()
    return f"₹{s}"


FACTS_FILE = DATA_DIR / "living_article_facts.json"


def get_facts_file() -> Path:
    target = getattr(globals(), "FACTS_FILE", None)
    if target is not None:
        if target.parent != DATA_DIR:
            return DATA_DIR / "living_article_facts.json"
        return target
    return DATA_DIR / "living_article_facts.json"


def load_living_article_facts(file_path: Optional[Path] = None) -> Dict[str, Any]:
    f = file_path or get_facts_file()
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_living_article_facts(facts_map: Dict[str, Any], file_path: Optional[Path] = None) -> None:
    f = file_path or get_facts_file()
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(facts_map, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[LIVING-ARTICLE] Could not save living article facts: {e}")


def compute_facts_hash(facts: Dict[str, Any]) -> str:
    """Computes SHA-256 hash of core substantive facts, ignoring timestamps/ephemeral fields."""
    import hashlib
    normalized = {}
    for k, v in sorted(facts.items()):
        if k in ("fetched_at", "update_time", "as_of", "reason", "now_str", "now_ist"):
            continue
        if v is not None and str(v).strip():
            normalized[k] = str(v).strip()
    raw = json.dumps(normalized, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_sub_num(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower().rstrip("x")
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", s)
    return float(m.group(0).replace(",", "")) if m else None


def extract_hard_facts(
    issue: Dict[str, Any],
    milestone: str,
    now_ist: Optional[_dt.datetime] = None
) -> Dict[str, Any]:
    """
    Extracts substantive hard facts from exchange/feed issue data:
    - Subscription multiples by category (QIB, NII, Retail, Total)
    - Unofficial GMP (always labelled unofficial)
    - Allotment status link + date
    - Listing open/close price vs issue price
    Returns empty dict if no verified hard facts exist.
    """
    facts: Dict[str, Any] = {"milestone": milestone}

    # 1. Subscription data extraction
    sub = issue.get("subscription")
    cats: Dict[str, Any] = {}
    if isinstance(sub, dict):
        cats = dict(sub.get("categories") or {})
        if sub.get("timesSubscribed") is not None:
            n = _parse_sub_num(sub.get("timesSubscribed"))
            if n is not None:
                facts["total_sub"] = f"{n:.2f}x"
    elif isinstance(sub, (int, float, str)):
        n = _parse_sub_num(sub)
        if n is not None:
            facts["total_sub"] = f"{n:.2f}x"

    # From activeCat dataList if available
    active_cat = issue.get("activeCat")
    if isinstance(active_cat, dict) and isinstance(active_cat.get("dataList"), list):
        for entry in active_cat["dataList"]:
            c_name = str(entry.get("category") or entry.get("catName") or "").lower()
            val = entry.get("noOfTotalMeant") or entry.get("timesSubscribed") or entry.get("ratio")
            n = _parse_sub_num(val)
            if n is not None:
                if "retail" in c_name or "rii" in c_name:
                    cats["retail"] = n
                elif "qib" in c_name:
                    cats["qib"] = n
                elif "nii" in c_name or "hni" in c_name:
                    cats["nii"] = n
                elif "total" in c_name:
                    facts["total_sub"] = f"{n:.2f}x"

    # Direct keys
    for k in ("retail", "rii", "retail_x"):
        if issue.get(k) is not None and "retail" not in cats:
            cats["retail"] = issue.get(k)
    for k in ("qib", "qib_x"):
        if issue.get(k) is not None and "qib" not in cats:
            cats["qib"] = issue.get(k)
    for k in ("nii", "hni", "nii_x"):
        if issue.get(k) is not None and "nii" not in cats:
            cats["nii"] = issue.get(k)
    for k in ("total", "overall", "times_subscribed", "timesSubscribed", "total_x"):
        if issue.get(k) is not None and "total_sub" not in facts:
            n = _parse_sub_num(issue.get(k))
            if n is not None:
                facts["total_sub"] = f"{n:.2f}x"

    for cat_name, val in cats.items():
        n = _parse_sub_num(val)
        if n is not None:
            facts[f"{cat_name}_sub"] = f"{n:.2f}x"

    # 2. Unofficial GMP extraction
    gmp_raw = issue.get("gmp") or issue.get("gmp_value") or issue.get("latest_gmp")
    if gmp_raw is not None:
        gmp_val = _parse_sub_num(gmp_raw)
        if gmp_val is not None:
            facts["unofficial_gmp"] = fmt_inr(int(gmp_val) if gmp_val.is_integer() else gmp_val)
            if issue.get("gmp_source"):
                facts["gmp_source"] = str(issue["gmp_source"])

    # 3. Allotment facts
    allot_date = issue.get("allotmentDate") or issue.get("allotment_date") or issue.get("regDate")
    if allot_date:
        facts["allotment_date"] = str(allot_date)
    allot_link = issue.get("allotment_url") or issue.get("allotment_link") or issue.get("registrar_url")
    if allot_link:
        facts["allotment_link"] = str(allot_link)
    if issue.get("registrar"):
        facts["registrar"] = str(issue["registrar"])

    # 4. Listing facts
    list_price = issue.get("listing_price") or issue.get("listingPrice") or issue.get("listing_open")
    if list_price is not None:
        lp = _parse_sub_num(list_price)
        if lp is not None:
            facts["listing_price"] = fmt_inr(int(lp) if lp.is_integer() else lp)
    issue_price = issue.get("issue_price") or issue.get("issuePrice") or issue.get("price")
    if issue_price is not None:
        ip = _parse_sub_num(issue_price)
        if ip is not None:
            facts["issue_price"] = fmt_inr(int(ip) if ip.is_integer() else ip)
    if "listing_price" in facts and "issue_price" in facts:
        lp_val = _parse_sub_num(facts["listing_price"])
        ip_val = _parse_sub_num(facts["issue_price"])
        if lp_val and ip_val and ip_val > 0:
            diff = lp_val - ip_val
            pct = (diff / ip_val) * 100
            facts["listing_gain_pct"] = f"{pct:+.1f}%"

    # Price band / issue size
    pb = issue.get("priceBand") or issue.get("price_band")
    if pb:
        facts["price_band"] = str(pb)
    sz = issue.get("issueSize") or issue.get("issue_size")
    if sz:
        facts["issue_size"] = f"{sz} Cr"

    # Must contain at least one hard operational fact to be valid
    has_sub = any(k.endswith("_sub") for k in facts)
    has_gmp = "unofficial_gmp" in facts
    has_allot = "allotment_link" in facts or (milestone == "allotment-day" and "allotment_date" in facts)
    has_list = "listing_price" in facts or (milestone == "listing-day" and ("issue_price" in facts or "price_band" in facts))
    has_opening_closing = milestone in ("opening-day", "closing-day") and ("price_band" in facts or "issue_size" in facts)

    if not (has_sub or has_gmp or has_allot or has_list or has_opening_closing):
        return {}

    return facts


def generate_plain_meaning(
    entity: str,
    milestone: str,
    facts: Dict[str, Any],
    now_ist: _dt.datetime
) -> str:
    """
    Generates one concise plain-English sentence explaining what the new figures mean.
    No boilerplate. Example: 'Retail bids are 4.20x the shares on offer by 3:00 PM, taking total subscription to 2.40x.'
    """
    t_str = now_ist.strftime("%I:%M %p").lstrip("0")

    retail = facts.get("retail_sub")
    total = facts.get("total_sub")
    qib = facts.get("qib_sub")
    nii = facts.get("nii_sub")
    gmp = facts.get("unofficial_gmp")

    if retail and total:
        return f"Retail bids are {retail} the shares on offer by {t_str}, taking total subscription to {total}."
    elif total:
        return f"Total subscription reached {total} the shares on offer by {t_str} across all bidder categories."
    elif retail:
        return f"Retail investor portion stands at {retail} the shares reserved by {t_str}."
    elif qib or nii:
        parts = []
        if qib:
            parts.append(f"QIB institutional demand is {qib}")
        if nii:
            parts.append(f"Non-institutional (NII) demand is {nii}")
        return f"{' and '.join(parts)} by {t_str}."

    if milestone == "allotment-day":
        reg = facts.get("registrar", "the designated registrar")
        link_str = " via the official registrar portal" if facts.get("allotment_link") else ""
        return f"Basis of allotment is finalized today; investors can verify application status{link_str} ({reg})."

    if milestone == "listing-day":
        lp = facts.get("listing_price")
        ip = facts.get("issue_price")
        gain = facts.get("listing_gain_pct")
        if lp and ip and gain:
            return f"Shares debuted at {lp} on exchanges, delivering a listing gain of {gain} over the issue price of {ip}."
        elif lp:
            return f"Shares debuted at {lp} on exchanges during morning trade."

    if gmp:
        return f"Unofficial grey market premium is indicated at {gmp} based on unlisted market bids."

    return f"Active bidding milestones and verified exchange data updated as of {t_str} IST."


def build_lifecycle_update_html(
    entity: str,
    milestone: str,
    facts_or_reason: Any = None,
    issue_or_now: Any = None,
    now_ist: Optional[_dt.datetime] = None
) -> str:
    """
    Constructs clean, semantic HTML for live milestone updates using CSS classes only (no inline styles).
    Supports either (entity, milestone, facts_dict, now_ist)
    or legacy/fallback (entity, milestone, reason_str, issue_dict, now_ist).
    """
    if isinstance(facts_or_reason, dict):
        facts = dict(facts_or_reason)
        actual_now = issue_or_now if isinstance(issue_or_now, _dt.datetime) else now_ist
    else:
        reason_str = str(facts_or_reason or "")
        issue_dict = issue_or_now if isinstance(issue_or_now, dict) else {}
        actual_now = now_ist
        facts = extract_hard_facts(issue_dict, milestone, actual_now) if issue_dict else {}
        if reason_str and "reason" not in facts:
            facts["reason"] = reason_str

    now_dt = (actual_now or _dt.datetime.now(IST)).astimezone(IST)
    milestone_title = milestone.replace("-", " ").title()
    plain_meaning = generate_plain_meaning(entity, milestone, facts, now_dt)

    # Build structured fact pills
    fact_items = []
    if facts.get("total_sub"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Total Sub:</strong> {facts["total_sub"]}</span>')
    if facts.get("retail_sub"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Retail:</strong> {facts["retail_sub"]}</span>')
    if facts.get("qib_sub"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>QIB:</strong> {facts["qib_sub"]}</span>')
    if facts.get("nii_sub"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>NII:</strong> {facts["nii_sub"]}</span>')
    if facts.get("unofficial_gmp"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Unofficial GMP:</strong> {facts["unofficial_gmp"]}</span>')
    if facts.get("allotment_date"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Allotment Date:</strong> {facts["allotment_date"]}</span>')
    if facts.get("allotment_link"):
        fact_items.append(f'<span class="ipob-fact-pill"><a href="{_html.escape(facts["allotment_link"])}" rel="noopener noreferrer" target="_blank">Check Allotment Status</a></span>')
    if facts.get("listing_price"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Listing Price:</strong> {facts["listing_price"]}</span>')
    if facts.get("issue_price"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Issue Price:</strong> {facts["issue_price"]}</span>')
    if facts.get("listing_gain_pct"):
        fact_items.append(f'<span class="ipob-fact-pill"><strong>Listing Gain:</strong> {facts["listing_gain_pct"]}</span>')

    facts_html = ""
    if fact_items:
        facts_html = f'<div class="ipob-update-facts">\n  {" ".join(fact_items)}\n</div>'

    reason_line = ""
    if facts.get("reason"):
        reason_line = f'<p class="ipob-update-milestone"><strong>Milestone:</strong> {_html.escape(facts["reason"])}</p>\n'

    return (
        f'<h4 class="ipob-update-headline">Live IPO Lifecycle Update: {_html.escape(entity)} ({milestone_title})</h4>\n'
        f'{reason_line}'
        f'<p class="ipob-update-meaning">{plain_meaning}</p>\n'
        f'{facts_html}'
    )


def find_active_ipo_due_for_update(
    now_dt: Optional[_dt.datetime] = None,
    calendar_data: Optional[List[Dict[str, Any]]] = None
) -> Optional[Dict[str, Any]]:
    """
    Finds an active IPO from the exchange feed or calendar with a milestone today
    (opening, closing, allotment, listing, or actively open for bidding) that has an existing
    canonical living post in WordPress AND carries verified new hard facts.
    Returns target metadata dict or None if no update is due.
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

    stored_facts = load_living_article_facts()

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

        facts = extract_hard_facts(item, milestone, now_ist)
        if not facts:
            continue

        facts["reason"] = desc
        current_hash = compute_facts_hash(facts)
        prev_record = stored_facts.get(str(wp_id))
        prev_hash = prev_record.get("hash") if prev_record else None

        if prev_hash and prev_hash == current_hash:
            continue

        return {
            "entity": name,
            "canonical": canonical,
            "milestone": milestone,
            "reason": desc,
            "issue": item,
            "facts": facts,
            "current_hash": current_hash,
            "prev_hash": prev_hash,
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
    Compares facts hash against bot state: updates post with facts_changed=True ONLY when hash differs.
    Returns update summary dict on success, or None if no update was due or executed.
    """
    target = find_active_ipo_due_for_update(now_dt, calendar_data)
    if not target:
        print("[LIVING-ARTICLE] No active IPO due for update with new hard facts.")
        return None

    wp_id = target["canonical"]["id"]
    now_ist = (now_dt or _dt.datetime.now(IST)).astimezone(IST)
    facts = target.get("facts") or extract_hard_facts(target.get("issue", {}), target["milestone"], now_ist)
    if not facts:
        log_living_article_update(wp_id, what_changed="no update due", skipped=True, reason="no verified hard facts", now=now_ist)
        return None

    current_hash = target.get("current_hash") or compute_facts_hash(facts)
    stored = load_living_article_facts()
    prev_record = stored.get(str(wp_id))
    prev_hash = prev_record.get("hash") if prev_record else None
    if prev_hash and prev_hash == current_hash:
        print(f"[LIVING-ARTICLE] Post #{wp_id} facts unchanged (hash {current_hash[:8]}). Skipping update.")
        log_living_article_update(wp_id, what_changed="facts unchanged", skipped=True, reason=f"hash {current_hash[:8]} unchanged", now=now_ist)
        return None

    getter = content_getter or get_post_content
    existing_content = getter(wp_id)
    if not existing_content:
        print(f"[LIVING-ARTICLE] Could not retrieve existing content for post #{wp_id}. Skipping.")
        return None

    update_block = build_lifecycle_update_html(
        target["entity"], target["milestone"], facts, now_ist
    )

    # Form milestone line for history
    sub_summary = []
    if facts.get("total_sub"):
        sub_summary.append(f"Total: {facts['total_sub']}")
    if facts.get("retail_sub"):
        sub_summary.append(f"Retail: {facts['retail_sub']}")
    if facts.get("unofficial_gmp"):
        sub_summary.append(f"Unofficial GMP: {facts['unofficial_gmp']}")
    if facts.get("listing_price"):
        sub_summary.append(f"Listed: {facts['listing_price']}")

    summary_str = f" ({', '.join(sub_summary)})" if sub_summary else ""
    m_line = f"{target['milestone'].replace('-', ' ').title()} updated{summary_str}"

    merged_content = build_living_article_update(
        existing_content,
        update_block,
        update_time=now_ist,
        milestone=target["milestone"],
        milestone_line=m_line
    )

    updater = post_updater or update_living_post
    ok = updater(
        post_id=wp_id,
        updated_content=merged_content,
        facts_changed=True,
        existing_content=existing_content,
        what_changed=target["reason"],
        old_facts=f"Prior hash: {prev_hash[:8] if prev_hash else 'initial'}",
        new_facts=f"New hash: {current_hash[:8]} | {', '.join(sub_summary) or target['reason']}",
    )

    if ok:
        stored[str(wp_id)] = {
            "hash": current_hash,
            "facts": facts,
            "updated_at": now_ist.isoformat(),
        }
        save_living_article_facts(stored)
        return {
            "id": wp_id,
            "title": target["canonical"]["title"],
            "url": target["canonical"].get("url", ""),
            "entity": target["entity"],
            "milestone": target["milestone"],
            "reason": target["reason"],
            "facts": facts,
            "hash": current_hash,
        }
    return None

