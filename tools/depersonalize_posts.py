"""
Batch Depersonalization, Brand Standard, and Compliance Sanitizer for IPOBulletin.com.
Per JOINT_WORK_ORDER T3.4 and CLAUDE_REVIEW_1 R1.

Fetches existing WordPress posts and pages via REST API and:
1. Replaces old personal byline cards with the neutral 'Team IPO Bulletin' -> /about-us/ card
   using BeautifulSoup element matching (div.ipob-editorial-byline-card).
2. Removes 'ipo-editorial-review-badge' blocks, verdict boxes, and placeholder peer tables
   (reusing quality.prepublish_gate.auto_fix).
3. Replaces all remaining author links (/author/...) with /about-us/.
4. Replaces any remaining occurrences of personal names with 'Team IPO Bulletin'.
5. Reports hits in titles, excerpts, media captions/alt text, and SEO meta.
6. Paginates using X-WP-TotalPages header across status=publish,draft,future,private.
7. Saves full JSON backups and writes 3 full before/after HTML samples to data/depersonalize_samples/.

Supports:
  --dry-run: (default) Generates detailed audit report without updating live site
  --execute: Actually pushes updates to WordPress REST API (requires explicit approval)
  --backup: Saves original post/page payloads to data/backups/
  --type: 'posts', 'pages', 'all' (default: 'all')
  --limit N: Limits processing to first N items (0 = no limit)
  --audit-media: Audit media library captions and alt text via /wp/v2/media
"""

import os
import sys
import re
import json
import base64
import argparse
import requests
from pathlib import Path
from datetime import datetime
from bs4 import BeautifulSoup
from typing import Dict, Any, List, Tuple, Optional

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD, DATA_DIR
from quality.prepublish_gate import auto_fix

BACKUP_DIR = DATA_DIR / "backups"
SAMPLES_DIR = DATA_DIR / "depersonalize_samples"
REPORT_FILE = DATA_DIR / "depersonalize_report.md"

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
        "User-Agent": "IPOBulletin-Depersonalizer/2.0"
    }

def clean_byline_card_soup(html: str, post_date_str: str = "") -> Tuple[str, bool, bool]:
    """
    Parses HTML with BeautifulSoup, searches for div.ipob-editorial-byline-card,
    and replaces the entire element with the standardized Team IPO Bulletin card.
    Returns: (modified_html, changed_flag, found_flag)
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
    """Runs full pipeline sanitization on HTML content."""
    fixes = []
    audit_notes = {"byline_found": False, "byline_changed": False}

    # 1. Standardize byline card via BeautifulSoup
    html, byline_changed, byline_found = clean_byline_card_soup(raw_html, post_date_str)
    audit_notes["byline_found"] = byline_found
    audit_notes["byline_changed"] = byline_changed
    if byline_changed:
        fixes.append("standardized byline card to Team IPO Bulletin -> /about-us/")
    elif not byline_found and "byline" in raw_html.lower():
        audit_notes["byline_note"] = "custom or non-card byline detected"

    # 2. Run prepublish_gate auto_fix (verdicts, claims, peer tables, advice FAQs)
    html, auto_fixes = auto_fix(html)
    fixes.extend(auto_fixes)

    # 3. Defensive scrub of residual personal names in content
    for name in PROHIBITED_NAMES:
        if name in html:
            html = html.replace(name, "Team IPO Bulletin")
            fixes.append(f"scrubbed residual name '{name}' from content")

    # 4. Rewriting /author/... URLs to /about-us/
    if "/author/" in html:
        html = re.sub(r'https?://ipobulletin\.com/author/[a-zA-Z0-9_\-]+/?', 'https://ipobulletin.com/about-us/', html)
        fixes.append("rewrote author profile links (/author/...) to /about-us/")

    # 5. Sanitize embedded JSON-LD schema scripts
    if 'application/ld+json' in html:
        soup_json = BeautifulSoup(html, "html.parser")
        json_changed = False
        for s in soup_json.find_all("script", type="application/ld+json"):
            if not s.string:
                continue
            try:
                data = json.loads(s.string)
            except Exception:
                continue

            graph = data.get("@graph", [data]) if isinstance(data, dict) else []
            for node in graph:
                if not isinstance(node, dict):
                    continue
                if node.get("@type") == "NewsArticle":
                    if node.get("author") != {"@type": "Organization", "name": "Team IPO Bulletin", "url": "https://ipobulletin.com/about-us/"}:
                        node["author"] = {"@type": "Organization", "name": "Team IPO Bulletin", "url": "https://ipobulletin.com/about-us/"}
                        json_changed = True
                    if "reviewedBy" in node:
                        node.pop("reviewedBy", None)
                        json_changed = True
                if node.get("@type") == "FAQPage":
                    for q in node.get("mainEntity", []):
                        if isinstance(q, dict) and "name" in q:
                            qname = q["name"]
                            if "\n" in qname:
                                q["name"] = qname.split("\n")[-1].strip()
                                json_changed = True

            if json_changed:
                s.string = json.dumps(data, indent=2, ensure_ascii=False)

        if json_changed:
            html = str(soup_json)
            fixes.append("sanitized embedded JSON-LD schema (author set to Organization, removed reviewedBy, cleaned FAQ text)")

    return html, fixes, audit_notes

def audit_item_metadata(item: Dict[str, Any]) -> List[str]:
    """Checks titles, excerpts, meta, and inline images for personal names."""
    findings = []
    title = (item.get("title", {}).get("raw") or item.get("title", {}).get("rendered", "")).strip()
    excerpt = (item.get("excerpt", {}).get("raw") or item.get("excerpt", {}).get("rendered", "")).strip()

    # Title check
    for name in PROHIBITED_NAMES:
        if name.lower() in title.lower():
            findings.append(f"Title contains '{name}': \"{title}\"")

    # Excerpt check
    for name in PROHIBITED_NAMES:
        if name.lower() in excerpt.lower():
            findings.append(f"Excerpt contains '{name}'")

    # Meta check (Rank Math, Yoast, aioseo)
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

    # Inline media check in content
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
    """
    Fetches items from a WordPress REST API endpoint paginating with X-WP-TotalPages.
    Includes status=publish,draft,future,private.
    """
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

def main():
    parser = argparse.ArgumentParser(description="Depersonalize and sanitize live WordPress posts and pages.")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Dry run mode (default: True)")
    parser.add_argument("--execute", action="store_true", default=False, help="Execute updates on WordPress (requires explicit flag)")
    parser.add_argument("--backup", action="store_true", default=False, help="Save original JSON backups to data/backups/")
    parser.add_argument("--type", choices=["posts", "pages", "all"], default="all", help="Target content type: posts, pages, or all")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of items per type (0 = all)")
    parser.add_argument("--audit-media", action="store_true", default=True, help="Also audit media library captions and alt text")
    args = parser.parse_args()

    is_dry_run = not args.execute

    mode_str = "DRY-RUN (Simulated — No changes written to WordPress)" if is_dry_run else "LIVE EXECUTION (Updating WordPress)"
    print("=" * 75)
    print(f"  IPOBULLETIN CONTENT DEPERSONALIZER & COMPLIANCE SANITIZER (v2.0)")
    print(f"  Execution Mode : {mode_str}")
    print(f"  Content Type   : {args.type.upper()}")
    print(f"  Backup Enabled : {'YES' if args.backup else 'NO'}")
    print(f"  Process Limit  : {args.limit if args.limit > 0 else 'ALL ITEMS (No Limit)'}")
    print(f"  Media Audit    : {'YES' if args.audit_media else 'NO'}")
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
                    "meta": item.get("meta")
                }
                for item in all_targets
            ], bf, indent=2)
        print(f"[BACKUP] Complete JSON backup of {len(all_targets)} item(s) saved to:\n  {backup_file}\n")

    # Processing and report building
    modified_items = []
    clean_items = []
    fix_type_counts: Dict[str, int] = {}
    meta_findings_total = 0
    samples_saved = 0

    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    report_item_details = []

    for item in all_targets:
        item_id = item.get("id")
        content_type = item.get("_content_type", "post")
        status = item.get("status", "publish")
        title = item.get("title", {}).get("raw") or item.get("title", {}).get("rendered", f"{content_type.capitalize()} {item_id}")
        link = item.get("link", f"{WP_URL}/?p={item_id}")
        date_str = (item.get("date") or "")[:10]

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

            # Save up to 3 before/after HTML samples
            if samples_saved < 3 and fixes:
                samples_saved += 1
                sample_prefix = f"sample_{samples_saved}_{content_type}_{item_id}"
                (SAMPLES_DIR / f"{sample_prefix}_before.html").write_text(raw_content, encoding="utf-8")
                (SAMPLES_DIR / f"{sample_prefix}_after.html").write_text(new_content, encoding="utf-8")
                print(f"[SAMPLE] Saved {sample_prefix} before/after HTML pair in {SAMPLES_DIR.name}/")

            if not is_dry_run:
                # Live Execution Path
                api_endpoint = "posts" if content_type == "post" else "pages"
                update_url = f"{WP_URL}/wp-json/wp/v2/{api_endpoint}/{item_id}"
                up_res = requests.post(update_url, headers=headers, json={"content": new_content}, timeout=30)
                if up_res.status_code == 200:
                    print(f"[LIVE OK] Updated {content_type} {item_id}: {title[:50]}")
                else:
                    print(f"[LIVE ERROR] Failed {content_type} {item_id}: HTTP {up_res.status_code} - {up_res.text[:120]}")
        else:
            clean_items.append(item)

    # Generate Top-Level Summary Report
    posts_total = sum(1 for x in all_targets if x.get("_content_type") == "post")
    pages_total = sum(1 for x in all_targets if x.get("_content_type") == "page")

    report_header = [
        "# Depersonalization & Brand Compliance Audit Report",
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

    if media_hits:
        report_header.append("### Flagged Media Library Assets:")
        for mh in media_hits:
            report_header.append(f"- **Media ID {mh['id']}** ([link]({mh['source_url']}))")
            for f in mh["findings"]:
                report_header.append(f"  - {f}")
        report_header.append("")
    else:
        report_header.append("- _No personal names discovered in media library captions or alt text._\n")

    report_header.extend([
        "## Before / After HTML Samples",
        f"Saved {samples_saved} before/after HTML pairs to `{SAMPLES_DIR.relative_to(BASE_DIR)}/`:",
        "- Review `sample_1_*`, `sample_2_*`, and `sample_3_*` in `data/depersonalize_samples/`.",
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
    print(f"  Media Library Hits    : {len(media_hits)}")
    print(f"  Samples Generated     : {samples_saved} in {SAMPLES_DIR.name}/")
    print(f"  Full Audit Report     : {REPORT_FILE}")
    print("=" * 75 + "\n")

if __name__ == "__main__":
    main()
