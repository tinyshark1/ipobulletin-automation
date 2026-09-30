"""
Batch Depersonalization, Brand Standard, and Compliance Sanitizer for IPOBulletin.com.
Per JOINT_WORK_ORDER T3, CLAUDE_REVIEW_1 R1, and CLAUDE_REVIEW_2 F1-F4.

Fetches existing WordPress posts and pages via REST API and:
1. Sanitizes embedded JSON-LD schemas FIRST (Claude Review 2 F1 & F2):
   - Sets author to {"@type": "Organization", "name": "Team IPO Bulletin", "url": "https://ipobulletin.com/about-us/"}
   - Recursively removes reviewedBy and every hasCredential
   - Drops standalone @type: Person nodes
   - Rebuilds FAQPage mainEntity with seo.ai_schema_builder.extract_faqs_from_html()
   - Drops FAQPage node if fewer than 2 FAQs found
2. Replaces personal byline cards with standardized Team IPO Bulletin -> /about-us/ card
3. Removes review badges, verdict boxes, and placeholder peer tables (prepublish_gate.auto_fix)
4. Rewrites /author/... URLs to /about-us/
5. Scrubs residual personal names in content text
6. Full execution safety guards (Claude Review 2 F3):
   - Throttle to >= 1s per update
   - Circuit breakers: stop if 5 consecutive failures or > 2% failure rate
   - Logs to data/depersonalize_execute_log.jsonl with sha256 old/new
   - --resume flag skips already OK ids
   - --ids flag runs on specific comma-separated IDs
   - Re-fetches before writing and skips if modified_gmt changed
   - Re-fetches after writing to verify no prohibited names, no reviewedBy, and valid JSON-LD
"""

import os
import sys
import re
import json
import time
import base64
import hashlib
import argparse
import requests
from pathlib import Path
from datetime import datetime, timezone
from bs4 import BeautifulSoup, NavigableString
from typing import Dict, Any, List, Tuple, Optional, Set

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD, DATA_DIR
from quality.prepublish_gate import auto_fix
from seo.ai_schema_builder import extract_faqs_from_html

BACKUP_DIR = DATA_DIR / "backups"
SAMPLES_DIR = DATA_DIR / "depersonalize_samples"
REPORT_FILE = DATA_DIR / "depersonalize_report.md"
EXECUTE_LOG_FILE = DATA_DIR / "depersonalize_execute_log.jsonl"

PROHIBITED_NAMES = [
    "Raj Verma",
    "Raj K Verma",
    "Raj K. Verma",
    "Raj K.  Verma",
    "Chandni",
]

CLEAN_BYLINE_TEMPLATE = """<div class="ipob-editorial-byline-card" style="margin: 16px 0 24px 0; padding: 14px 18px; background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(148, 163, 184, 0.22); border-left: 4px solid #38bdf8; border-radius: 8px; font-size: 0.88rem; line-height: 1.5; color: inherit; text-align: left;">
  <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px;">
    <div>
      <span><strong>By <a href="https://ipobulletin.com/about-us/" style="color: #38bdf8; text-decoration: underline; font-weight: 600;">Team IPO Bulletin</a></strong></span>
    </div>
    <div style="font-size: 0.82rem; opacity: 0.85;">
      <span>Published: {pub_date}</span>
    </div>
  </div>
  <div style="font-size: 0.82rem; opacity: 0.85; border-top: 1px solid rgba(148, 163, 184, 0.15); padding-top: 8px; text-align: left;">
    Informational content only, not investment advice. Figures are taken from public filings and market trackers named in the article; please verify with the offer document (RHP) before investing.
  </div>
</div>"""

def get_auth_headers() -> Dict[str, str]:
    if not WP_USER or not WP_APP_PASSWORD:
        raise ValueError("WP_USER or WP_APP_PASSWORD not set in environment or .env")
    token = base64.b64encode(f"{WP_USER}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
    return {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json",
        "User-Agent": "IPOBulletin-Depersonalizer/2.1"
    }

def clean_credentials_and_review(obj: Any) -> bool:
    """Recursively removes reviewedBy and every hasCredential from dict or list."""
    changed = False
    if isinstance(obj, dict):
        if "reviewedBy" in obj:
            obj.pop("reviewedBy")
            changed = True
        if "hasCredential" in obj:
            obj.pop("hasCredential")
            changed = True
        for k, v in list(obj.items()):
            if isinstance(v, (dict, list)):
                if clean_credentials_and_review(v):
                    changed = True
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, (dict, list)):
                if clean_credentials_and_review(item):
                    changed = True
    return changed

def sanitize_jsonld(html: str, clean_html_for_faqs: str) -> Tuple[str, List[str]]:
    """
    Sanitizes embedded JSON-LD scripts FIRST (Claude Review #2 F1 & F2).
    - author must be exactly {"@type":"Organization","name":"Team IPO Bulletin","url":"https://ipobulletin.com/about-us/"}
    - removes reviewedBy and every hasCredential (including nested)
    - drops standalone @type: Person nodes
    - rebuilds FAQPage mainEntity using extract_faqs_from_html(clean_html_for_faqs)
    - drops FAQPage node if fewer than 2 FAQs found
    """
    if "application/ld+json" not in html:
        return html, []

    soup = BeautifulSoup(html, "html.parser")
    fixes = []
    json_modified = False

    target_author = {
        "@type": "Organization",
        "name": "Team IPO Bulletin",
        "url": "https://ipobulletin.com/about-us/"
    }

    for s in soup.find_all("script", type="application/ld+json"):
        if not s.string:
            continue
        try:
            data = json.loads(s.string)
        except Exception:
            continue

        changed_in_script = clean_credentials_and_review(data)

        is_graph = isinstance(data, dict) and "@graph" in data
        nodes = data.get("@graph", []) if is_graph else ([data] if isinstance(data, dict) else data)
        new_nodes = []

        for node in nodes:
            if not isinstance(node, dict):
                new_nodes.append(node)
                continue

            node_type = node.get("@type")

            # Drop standalone Person nodes
            if node_type == "Person":
                changed_in_script = True
                continue

            # Standardize author to Organization Team IPO Bulletin
            if "author" in node:
                if node["author"] != target_author:
                    node["author"] = target_author
                    changed_in_script = True

            # Rebuild FAQPage from rewritten clean HTML
            if node_type == "FAQPage":
                faqs = extract_faqs_from_html(clean_html_for_faqs)
                if len(faqs) >= 2:
                    node["mainEntity"] = [
                        {
                            "@type": "Question",
                            "name": f["question"],
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": f["answer"]
                            }
                        }
                        for f in faqs
                    ]
                    new_nodes.append(node)
                    changed_in_script = True
                else:
                    # Drop FAQPage if fewer than 2 FAQs found
                    changed_in_script = True
                    continue
            else:
                new_nodes.append(node)

        if changed_in_script:
            if is_graph:
                data["@graph"] = new_nodes
            elif isinstance(data, list):
                data = new_nodes
            s.string = json.dumps(data, indent=2, ensure_ascii=False)
            json_modified = True

    if json_modified:
        fixes.append("sanitized JSON-LD schema (author=Organization Team IPO Bulletin, removed reviewedBy/hasCredential, rebuilt FAQPage)")
        return str(soup), fixes

    return html, []

def clean_byline_card_soup(html: str, post_date_str: str = "") -> Tuple[str, bool, bool]:
    """
    Parses HTML with BeautifulSoup, searches for div.ipob-editorial-byline-card,
    and replaces the entire element with the standardized Team IPO Bulletin card.
    """
    if "ipob-editorial-byline-card" not in html:
        return html, False, False

    soup = BeautifulSoup(html, "html.parser")
    byline_elem = soup.find("div", class_="ipob-editorial-byline-card")
    if byline_elem is None:
        byline_elem = soup.find(lambda tag: tag.name == "div" and "ipob-editorial-byline-card" in tag.get("class", []))

    if byline_elem is None:
        return html, False, False

    pub_date = post_date_str or "IPO Bulletin Editorial"
    clean_card_html = CLEAN_BYLINE_TEMPLATE.format(pub_date=pub_date)
    new_card_soup = BeautifulSoup(clean_card_html, "html.parser").find("div")

    current_text = byline_elem.get_text()
    if "Team IPO Bulletin" in current_text and "Raj Verma" not in current_text and "Informational content only" in current_text:
        link = byline_elem.find("a")
        if link and link.get("href") == "https://ipobulletin.com/about-us/":
            return html, False, True

    byline_elem.replace_with(new_card_soup)
    return str(soup), True, True

def sanitize_content(raw_html: str, post_date_str: str = "") -> Tuple[str, List[str], Dict[str, Any]]:
    """Runs full pipeline sanitization in correct operational order (F1 & F2)."""
    fixes = []
    audit_notes = {"byline_found": False, "byline_changed": False}

    # 1. Pre-generate auto_fixed HTML so FAQs and body text are clean
    clean_body_html, auto_fixes = auto_fix(raw_html)
    fixes.extend(auto_fixes)

    # 2. Standardize byline card via BeautifulSoup
    html, byline_changed, byline_found = clean_byline_card_soup(clean_body_html, post_date_str)
    audit_notes["byline_found"] = byline_found
    audit_notes["byline_changed"] = byline_changed
    if byline_changed:
        fixes.append("standardized byline card to Team IPO Bulletin -> /about-us/")

    # 3. Sanitize embedded JSON-LD FIRST (on original structural data using clean HTML for FAQs)
    html, json_fixes = sanitize_jsonld(html, clean_body_html)
    fixes.extend(json_fixes)

    # 4. Rewriting /author/... URLs to /about-us/
    if "/author/" in html:
        html = re.sub(r'https?://ipobulletin\.com/author/[a-zA-Z0-9_\-]+/?', 'https://ipobulletin.com/about-us/', html)
        fixes.append("rewrote author profile links (/author/...) to /about-us/")

    # 5. Scrub residual personal names in content text nodes (outside script/style)
    soup = BeautifulSoup(html, "html.parser")
    text_changed = False
    for el in soup.find_all(string=True):
        if el.parent and el.parent.name in ["script", "style"]:
            continue
        original_text = str(el)
        modified_text = original_text
        for name in PROHIBITED_NAMES:
            if name in modified_text:
                modified_text = modified_text.replace(name, "Team IPO Bulletin")
                text_changed = True
        if "Raj oversees" in modified_text:
            modified_text = modified_text.replace("Raj oversees", "The editorial desk oversees")
            text_changed = True
        if modified_text != original_text:
            el.replace_with(NavigableString(modified_text))

    if text_changed:
        html = str(soup)
        fixes.append("scrubbed residual personal names from content text")

    return html, fixes, audit_notes

def audit_item_metadata(item: Dict[str, Any]) -> List[str]:
    """Checks titles, excerpts, meta, and inline images for personal names."""
    findings = []
    title = (item.get("title", {}).get("raw") or item.get("title", {}).get("rendered", "")).strip()
    excerpt = (item.get("excerpt", {}).get("raw") or item.get("excerpt", {}).get("rendered", "")).strip()

    for name in PROHIBITED_NAMES:
        if name.lower() in title.lower():
            findings.append(f"Title contains '{name}': \"{title}\"")
        if name.lower() in excerpt.lower():
            findings.append(f"Excerpt contains '{name}'")

    meta = item.get("meta") or {}
    if isinstance(meta, dict):
        for k, v in meta.items():
            if isinstance(v, str):
                for name in PROHIBITED_NAMES:
                    if name.lower() in v.lower():
                        findings.append(f"Meta field '{k}' contains '{name}'")

    aioseo = item.get("aioseo_meta_data")
    if isinstance(aioseo, list):
        for entry in aioseo:
            entry_str = json.dumps(entry)
            for name in PROHIBITED_NAMES:
                if name.lower() in entry_str.lower():
                    findings.append(f"AIOSEO meta contains '{name}'")

    raw_content = item.get("content", {}).get("raw") or item.get("content", {}).get("rendered", "")
    if "<img" in raw_content:
        soup = BeautifulSoup(raw_content, "html.parser")
        for img in soup.find_all("img"):
            alt = img.get("alt", "")
            for name in PROHIBITED_NAMES:
                if name.lower() in alt.lower():
                    findings.append(f"Inline img alt contains '{name}': \"{alt}\"")
        for cap in soup.find_all(["figcaption", "p"], class_=re.compile("wp-caption-text|caption", re.I)):
            cap_text = cap.get_text()
            for name in PROHIBITED_NAMES:
                if name.lower() in cap_text.lower():
                    findings.append(f"Inline caption contains '{name}': \"{cap_text[:80]}\"")

    return findings

def fetch_wp_endpoint(endpoint: str, headers: Dict[str, str], limit: int = 0) -> List[Dict[str, Any]]:
    """Fetches items from a WordPress REST API endpoint paginating with X-WP-TotalPages."""
    items = []
    page = 1
    per_page = 100
    statuses = "publish,draft,future,private"

    print(f"[FETCH] Starting query on {WP_URL}/wp-json/wp/v2/{endpoint} (statuses: {statuses})...")
    total_pages = None
    total_items = None

    while True:
        url = f"{WP_URL}/wp-json/wp/v2/{endpoint}?per_page={per_page}&page={page}&status={statuses}&context=edit"
        try:
            res = requests.get(url, headers=headers, timeout=35)
        except Exception as e:
            print(f"[FETCH] Error on page {page}: {e}. Retrying once...")
            res = requests.get(url, headers=headers, timeout=45)

        if total_pages is None:
            total_pages = int(res.headers.get("X-WP-TotalPages", 1))
            total_items = int(res.headers.get("X-WP-Total", 0))
            print(f"[FETCH] Discovered {total_items} total {endpoint} across {total_pages} page(s).")

        if res.status_code != 200:
            print(f"[FETCH] Completed {endpoint} retrieval (status {res.status_code}).")
            break

        batch = res.json()
        if not batch or not isinstance(batch, list):
            break

        items.extend(batch)
        print(f"[FETCH] Page {page}/{total_pages} ({len(items)}/{total_items} items collected)")

        if limit > 0 and len(items) >= limit:
            items = items[:limit]
            print(f"[FETCH] Limit of {limit} reached.")
            break

        if page >= total_pages:
            break
        page += 1

    print(f"[FETCH] Completed: {len(items)} total {endpoint} retrieved.\n")
    return items

def audit_media_library(headers: Dict[str, str], limit: int = 0) -> List[Dict[str, Any]]:
    """Scans WP media library for personal names in captions, alt text, title, and description."""
    print(f"[MEDIA AUDIT] Scanning WordPress Media Library...")
    page = 1
    per_page = 100
    media_hits = []
    total_pages = None
    total_media = 0

    while True:
        url = f"{WP_URL}/wp-json/wp/v2/media?per_page={per_page}&page={page}&context=edit"
        try:
            res = requests.get(url, headers=headers, timeout=35)
        except Exception as e:
            print(f"[MEDIA AUDIT] Retry page {page} due to {e}")
            res = requests.get(url, headers=headers, timeout=45)

        if res.status_code != 200:
            break

        if total_pages is None:
            total_pages = int(res.headers.get("X-WP-TotalPages", 1))
            print(f"[MEDIA AUDIT] Total media pages: {total_pages}")

        batch = res.json()
        if not batch or not isinstance(batch, list):
            break

        total_media += len(batch)
        for m in batch:
            mid = m.get("id")
            title = (m.get("title") or {}).get("raw", "")
            alt = m.get("alt_text", "")
            caption = (m.get("caption") or {}).get("raw", "")
            desc = (m.get("description") or {}).get("raw", "")
            source_url = m.get("source_url", "")

            found = []
            for field, val in [("alt_text", alt), ("caption", caption), ("title", title), ("description", desc)]:
                for name in PROHIBITED_NAMES:
                    if name.lower() in val.lower():
                        found.append(f"{field}: \"{val[:100]}\"")

            if found:
                media_hits.append({
                    "id": mid,
                    "source_url": source_url,
                    "findings": found
                })

        if limit > 0 and total_media >= limit:
            break
        if page >= total_pages:
            break
        page += 1

    print(f"[MEDIA AUDIT] Complete: audited {total_media} media items, found {len(media_hits)} hit(s).\n")
    return media_hits

def verify_live_item(endpoint: str, item_id: int, headers: Dict[str, str]) -> Tuple[bool, List[str]]:
    """Claude Review 2 F3.7: Re-fetch and check no 'Raj', no 'reviewedBy', and valid JSON-LD."""
    url = f"{WP_URL}/wp-json/wp/v2/{endpoint}/{item_id}?context=edit"
    try:
        res = requests.get(url, headers=headers, timeout=25)
        if res.status_code != 200:
            return False, [f"HTTP {res.status_code} on re-fetch"]
        data = res.json()
        content = data.get("content", {}).get("raw", "")
        
        errors = []
        # Check prohibited names
        for name in PROHIBITED_NAMES:
            if name.lower() in content.lower():
                errors.append(f"Content still contains '{name}'")
        
        # Check reviewedBy
        if "reviewedby" in content.lower():
            errors.append("Content still contains 'reviewedBy'")
            
        # Check JSON-LD
        if "application/ld+json" in content:
            soup = BeautifulSoup(content, "html.parser")
            for s in soup.find_all("script", type="application/ld+json"):
                if not s.string:
                    continue
                try:
                    js = json.loads(s.string)
                    nodes = js.get("@graph", [js]) if isinstance(js, dict) else js
                    for n in nodes:
                        if isinstance(n, dict):
                            if n.get("@type") == "Person":
                                errors.append("JSON-LD still contains Person node")
                            if "reviewedBy" in n:
                                errors.append("JSON-LD still contains reviewedBy")
                            if "hasCredential" in n:
                                errors.append("JSON-LD still contains hasCredential")
                            if "author" in n:
                                a = n["author"]
                                if a.get("@type") != "Organization" or a.get("name") != "Team IPO Bulletin":
                                    errors.append(f"JSON-LD author invalid: {a}")
                except Exception as e:
                    errors.append(f"JSON-LD parse error: {e}")
                    
        return len(errors) == 0, errors
    except Exception as e:
        return False, [str(e)]

def load_completed_ids() -> Set[int]:
    """Reads data/depersonalize_execute_log.jsonl to support --resume."""
    completed = set()
    if EXECUTE_LOG_FILE.exists():
        for line in EXECUTE_LOG_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if rec.get("status") == "OK" and "id" in rec:
                    completed.add(rec["id"])
            except Exception:
                pass
    return completed

def log_execution_record(record: Dict[str, Any]):
    """Appends execution record to data/depersonalize_execute_log.jsonl."""
    EXECUTE_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(EXECUTE_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def main():
    parser = argparse.ArgumentParser(description="Depersonalize and sanitize live WordPress posts and pages.")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Dry run mode (default: True)")
    parser.add_argument("--execute", action="store_true", default=False, help="Execute updates on WordPress (requires explicit approval)")
    parser.add_argument("--backup", action="store_true", default=False, help="Save original JSON backups to data/backups/")
    parser.add_argument("--type", choices=["posts", "pages", "all"], default="all", help="Target content type: posts, pages, or all")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of items per type (0 = all)")
    parser.add_argument("--audit-media", action="store_true", default=False, help="Audit media library captions and alt text")
    parser.add_argument("--ids", type=str, default="", help="Comma-separated IDs of specific posts/pages to process")
    parser.add_argument("--resume", action="store_true", default=False, help="Skip IDs already successfully updated in execute log")
    parser.add_argument("--rate-limit", type=float, default=1.2, help="Seconds to sleep between live updates (min 1.0s)")
    args = parser.parse_args()

    is_dry_run = not args.execute
    target_ids = set([int(i.strip()) for i in args.ids.split(",") if i.strip()]) if args.ids else set()

    mode_str = "DRY-RUN (Simulated — No changes written to WordPress)" if is_dry_run else "LIVE EXECUTION (Updating WordPress)"
    print("=" * 75)
    print(f"  IPOBULLETIN CONTENT DEPERSONALIZER & COMPLIANCE SANITIZER (v2.1)")
    print(f"  Execution Mode : {mode_str}")
    print(f"  Content Type   : {args.type.upper()}")
    print(f"  Target IDs     : {sorted(list(target_ids)) if target_ids else 'ALL'}")
    print(f"  Resume Mode    : {'YES' if args.resume else 'NO'}")
    print(f"  Rate Limit     : {max(1.0, args.rate_limit):.1f}s per update")
    print(f"  Backup Enabled : {'YES' if args.backup else 'NO'}")
    print("=" * 75)

    headers = get_auth_headers()
    all_targets = []

    # Fetch posts
    if args.type in ["posts", "all"]:
        posts = fetch_wp_endpoint("posts", headers, limit=args.limit)
        for p in posts:
            p["_content_type"] = "post"
        all_targets.extend(posts)

    # Fetch pages
    if args.type in ["pages", "all"]:
        pages = fetch_wp_endpoint("pages", headers, limit=args.limit)
        for p in pages:
            p["_content_type"] = "page"
        all_targets.extend(pages)

    # Filter by --ids if provided
    if target_ids:
        all_targets = [x for x in all_targets if x.get("id") in target_ids]
        print(f"[FILTER] Filtered targets to {len(all_targets)} item(s) matching --ids {sorted(list(target_ids))}\n")

    # Optional media library audit
    media_hits = []
    if args.audit_media:
        media_hits = audit_media_library(headers, limit=args.limit)

    # Backup original payloads
    if args.backup and all_targets:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        backup_file = BACKUP_DIR / f"content_backup_full_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(backup_file, "w", encoding="utf-8") as bf:
            json.dump([
                {
                    "id": item.get("id"),
                    "type": item.get("_content_type"),
                    "status": item.get("status"),
                    "slug": item.get("slug"),
                    "title": item.get("title", {}).get("raw", ""),
                    "excerpt": item.get("excerpt", {}).get("raw", ""),
                    "content": item.get("content", {}).get("raw", ""),
                    "modified_gmt": item.get("modified_gmt"),
                    "meta": item.get("meta")
                }
                for item in all_targets
            ], bf, indent=2)
        print(f"[BACKUP] Complete JSON backup of {len(all_targets)} item(s) saved to:\n  {backup_file}\n")

    # Resume support
    completed_ids = load_completed_ids() if args.resume else set()
    if completed_ids:
        print(f"[RESUME] Loaded {len(completed_ids)} completed IDs from log.")

    # Processing state
    modified_items = []
    clean_items = []
    fix_type_counts: Dict[str, int] = {}
    meta_findings_total = 0
    samples_saved = 0
    consecutive_failures = 0
    total_attempted = 0
    total_failed = 0

    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    report_item_details = []

    for item in all_targets:
        item_id = item.get("id")
        content_type = item.get("_content_type", "post")
        status = item.get("status", "publish")
        title = item.get("title", {}).get("raw") or item.get("title", {}).get("rendered", f"{content_type.capitalize()} {item_id}")
        link = item.get("link", f"{WP_URL}/?p={item_id}")
        date_str = (item.get("date") or "")[:10]
        original_modified_gmt = item.get("modified_gmt")

        if args.resume and item_id in completed_ids:
            print(f"[RESUME SKIP] ID {item_id} already marked OK in execute log.")
            continue

        raw_content = item.get("content", {}).get("raw", "")
        if not raw_content:
            raw_content = item.get("content", {}).get("rendered", "")

        # Audit metadata
        meta_hits = audit_item_metadata(item)
        if meta_hits:
            meta_findings_total += len(meta_hits)

        # Sanitize HTML content
        new_content, fixes, audit_notes = sanitize_content(raw_content, date_str)

        needs_update = len(fixes) > 0 or len(meta_hits) > 0

        sha_old = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()
        sha_new = hashlib.sha256(new_content.encode("utf-8")).hexdigest()

        if needs_update:
            modified_items.append(item)
            for f in fixes:
                fix_type_counts[f] = fix_type_counts.get(f, 0) + 1

            detail_lines = [
                f"### {content_type.upper()} {item_id}: [{title}]({link})",
                f"- **Status:** `{status}` | **Published Date:** `{date_str or 'N/A'}`",
                f"- **Content Modifications ({len(fixes)}):**"
            ]
            if fixes:
                for f in fixes:
                    detail_lines.append(f"  - {f}")
            else:
                detail_lines.append("  - _No body HTML changes required_")

            if meta_hits:
                detail_lines.append(f"- **Metadata & Media Findings ({len(meta_hits)}):**")
                for mh in meta_hits:
                    detail_lines.append(f"  - ⚠️ {mh}")

            detail_lines.append("")
            report_item_details.append("\n".join(detail_lines))

            # Save specific requested samples (F4: 3229, 3227, and about-us page 11) or first 3
            is_priority_sample = item_id in [3229, 3227, 11]
            if (is_priority_sample or samples_saved < 3) and fixes:
                samples_saved += 1
                sample_prefix = f"sample_{content_type}_{item_id}"
                (SAMPLES_DIR / f"{sample_prefix}_before.html").write_text(raw_content, encoding="utf-8")
                (SAMPLES_DIR / f"{sample_prefix}_after.html").write_text(new_content, encoding="utf-8")
                print(f"[SAMPLE] Saved {sample_prefix} before/after HTML pair in {SAMPLES_DIR.name}/")

                # If post 3229, dump JSON-LD of 'after'
                if item_id == 3229:
                    soup_dump = BeautifulSoup(new_content, "html.parser")
                    s_tag = soup_dump.find("script", type="application/ld+json")
                    if s_tag and s_tag.string:
                        (SAMPLES_DIR / "sample_post_3229_after_jsonld.json").write_text(s_tag.string, encoding="utf-8")
                        print(f"[SAMPLE] Saved sample_post_3229_after_jsonld.json in {SAMPLES_DIR.name}/")

            if not is_dry_run:
                # Live Execution Path with F3 Safety Guards
                total_attempted += 1
                api_endpoint = "posts" if content_type == "post" else "pages"
                item_url = f"{WP_URL}/wp-json/wp/v2/{api_endpoint}/{item_id}?context=edit"

                # Guard F3.6: Re-fetch and check modified_gmt
                skip_edit = False
                try:
                    curr_res = requests.get(item_url, headers=headers, timeout=25)
                    if curr_res.status_code == 200:
                        live_gmt = curr_res.json().get("modified_gmt")
                        if live_gmt and original_modified_gmt and live_gmt != original_modified_gmt:
                            print(f"[SKIP CONFLICT] {content_type} {item_id}: modified_gmt changed ({original_modified_gmt} -> {live_gmt}). Skipping.")
                            log_execution_record({
                                "id": item_id, "type": content_type, "http_status": 409,
                                "status": "SKIPPED_CONFLICT", "fixes": fixes, "sha256_old": sha_old,
                                "sha256_new": sha_new, "timestamp": datetime.now(timezone.utc).isoformat(),
                                "error": "modified_gmt changed after dry run"
                            })
                            skip_edit = True
                except Exception as e:
                    print(f"[WARN] Failed pre-fetch check for {item_id}: {e}")

                if skip_edit:
                    continue

                # Execute update
                update_url = f"{WP_URL}/wp-json/wp/v2/{api_endpoint}/{item_id}"
                up_res = requests.post(update_url, headers=headers, json={"content": new_content}, timeout=35)

                if up_res.status_code == 200:
                    # Guard F3.7: Re-fetch and verify live state
                    verified, v_errors = verify_live_item(api_endpoint, item_id, headers)
                    if verified:
                        consecutive_failures = 0
                        print(f"[LIVE OK] Updated & Verified {content_type} {item_id}: {title[:50]}")
                        log_execution_record({
                            "id": item_id, "type": content_type, "http_status": 200,
                            "status": "OK", "fixes": fixes, "sha256_old": sha_old,
                            "sha256_new": sha_new, "timestamp": datetime.now(timezone.utc).isoformat()
                        })
                    else:
                        consecutive_failures += 1
                        total_failed += 1
                        err_str = f"Verification failed: {', '.join(v_errors)}"
                        print(f"[LIVE VERIFY FAILED] {content_type} {item_id}: {err_str}")
                        log_execution_record({
                            "id": item_id, "type": content_type, "http_status": 200,
                            "status": "FAILED", "fixes": fixes, "sha256_old": sha_old,
                            "sha256_new": sha_new, "timestamp": datetime.now(timezone.utc).isoformat(),
                            "error": err_str
                        })
                else:
                    consecutive_failures += 1
                    total_failed += 1
                    err_str = f"HTTP {up_res.status_code}: {up_res.text[:120]}"
                    print(f"[LIVE ERROR] Failed {content_type} {item_id}: {err_str}")
                    log_execution_record({
                        "id": item_id, "type": content_type, "http_status": up_res.status_code,
                        "status": "FAILED", "fixes": fixes, "sha256_old": sha_old,
                        "sha256_new": sha_new, "timestamp": datetime.now(timezone.utc).isoformat(),
                        "error": err_str
                    })

                # Guard F3.2: Stop if 5 consecutive failures
                if consecutive_failures >= 5:
                    print(f"\n[CIRCUIT BREAKER] 5 consecutive failures reached! Halting execution immediately.")
                    break

                # Guard F3.2: Stop if > 2% failure rate after 20 items
                if total_attempted >= 20 and (total_failed / total_attempted) > 0.02:
                    print(f"\n[CIRCUIT BREAKER] Failure rate > 2% ({total_failed}/{total_attempted})! Halting execution immediately.")
                    break

                # Guard F3.1: Throttle to >= 1.0s
                time.sleep(max(1.0, args.rate_limit))
        else:
            clean_items.append(item)

    # Generate Top-Level Summary Report
    posts_total = sum(1 for x in all_targets if x.get("_content_type") == "post")
    pages_total = sum(1 for x in all_targets if x.get("_content_type") == "page")

    report_header = [
        "# Depersonalization & Brand Compliance Audit Report (v2.1)",
        f"- **Generated At:** {datetime.now().strftime('%Y-%m-%d %I:%M:%S %p IST')}",
        f"- **Execution Mode:** {mode_str}",
        f"- **Total Content Evaluated:** {len(all_targets)} items ({posts_total} posts, {pages_total} pages)",
        f"- **Total Items Needing Modification:** {len(modified_items)}",
        f"- **Total Items Already Compliant:** {len(clean_items)}",
        f"- **Media Library Items Audited:** {len(media_hits)} hit(s) flagged",
        "",
        "## Summary of Required Modifications by Category",
        ""
    ]

    for fix_name, count in sorted(fix_type_counts.items(), key=lambda x: -x[1]):
        report_header.append(f"- **{fix_name}:** {count} item(s)")

    if not fix_type_counts:
        report_header.append("- _No content modifications needed._")

    report_header.extend([
        "",
        "## Metadata & Media Library Findings",
        f"- **Total Inline Metadata/Title Hits:** {meta_findings_total}",
        f"- **Total Media Library Assets Flagged:** {len(media_hits)}",
        ""
    ])

    report_header.extend([
        "## Fresh Before / After HTML Samples",
        f"Saved samples to `{SAMPLES_DIR.relative_to(BASE_DIR)}/`:",
        "- `sample_post_3229_before.html` & `sample_post_3229_after.html` (S.G. Encon)",
        "- `sample_post_3227_before.html` & `sample_post_3227_after.html` (Electromech Infraprojects)",
        "- `sample_page_11_before.html` & `sample_page_11_after.html` (About Us Page)",
        "- `sample_post_3229_after_jsonld.json` (Full JSON-LD dump of post 3229)",
        "",
        "---",
        "",
        "## Detailed Item-by-Item Breakdown",
        ""
    ])

    full_report = "\n".join(report_header) + "\n".join(report_item_details)

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(full_report, encoding="utf-8")

    print("\n" + "=" * 75)
    print("  AUDIT COMPLETE — SUMMARY")
    print(f"  Total Items Evaluated : {len(all_targets)} ({posts_total} posts, {pages_total} pages)")
    print(f"  Items Needing Fixes   : {len(modified_items)}")
    print(f"  Items Already Clean   : {len(clean_items)}")
    print(f"  Samples Generated     : in {SAMPLES_DIR.name}/")
    print(f"  Full Audit Report     : {REPORT_FILE}")
    print("=" * 75 + "\n")

if __name__ == "__main__":
    main()
