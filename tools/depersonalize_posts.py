"""
Batch Depersonalization and Compliance Sanitizer for IPOBulletin.com.
Per JOINT_WORK_ORDER T3.4.

Fetches existing WordPress posts via REST API and:
1. Replaces old personal byline cards with the neutral 'Team IPO Bulletin' -> /about-us/ card.
2. Removes 'ipo-editorial-review-badge' blocks, verdict boxes, and placeholder peer tables (reusing quality.prepublish_gate.auto_fix).
3. Replaces all remaining author links (/author/...) with /about-us/.
4. Replaces any remaining occurrences of personal names with 'Team IPO Bulletin'.

Supports:
  --dry-run: (default) Generates detailed diff and audit report to data/depersonalize_report.md
  --backup: Saves original post payloads to data/backups/ before changes
  --limit N: Limits processing to first N posts
  --execute: Actually pushes updates to WordPress REST API (requires explicit user confirmation)
"""

import os
import sys
import json
import base64
import argparse
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD, DATA_DIR
from quality.prepublish_gate import auto_fix

BACKUP_DIR = DATA_DIR / "backups"
REPORT_FILE = DATA_DIR / "depersonalize_report.md"

def get_auth_headers() -> Dict[str, str]:
    if not WP_USER or not WP_APP_PASSWORD:
        raise ValueError("WP_USER or WP_APP_PASSWORD not set in environment or .env")
    token = base64.b64encode(f"{WP_USER}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
    return {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json",
        "User-Agent": "IPOBulletin-Depersonalizer/1.0"
    }

def clean_byline_card(html: str, post_date_str: str = "") -> Tuple[str, bool]:
    """Replaces or standardizes the byline card to Team IPO Bulletin -> /about-us/."""
    changed = False
    
    # Standard clean byline card
    clean_card = f"""<div class="ipob-editorial-byline-card" style="margin: 16px 0 24px 0; padding: 14px 18px; background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(148, 163, 184, 0.22); border-left: 4px solid #38bdf8; border-radius: 8px; font-size: 0.88rem; line-height: 1.5; color: inherit; text-align: left;">
  <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px;">
    <div>
      <span><strong>By <a href="https://ipobulletin.com/about-us/" style="color: #38bdf8; text-decoration: underline; font-weight: 600;">Team IPO Bulletin</a></strong></span>
    </div>
    <div style="font-size: 0.82rem; opacity: 0.85;">
      <span>Published: {post_date_str or 'IPO Bulletin Editorial'}</span>
    </div>
  </div>
  <div style="font-size: 0.82rem; opacity: 0.85; border-top: 1px solid rgba(148, 163, 184, 0.15); padding-top: 8px; text-align: left;">
    Informational content only, not investment advice. Figures are taken from public filings and market trackers named in the article; please verify with the offer document (RHP) before investing.
  </div>
</div>"""

    # If byline card exists, replace it
    if "ipob-editorial-byline-card" in html:
        # Find start and closing of the byline card div
        start_idx = html.find('<div class="ipob-editorial-byline-card"')
        if start_idx != -1:
            # Look for closing </div> matching this card
            end_card_marker = "</div>\n</div>"
            end_idx = html.find(end_card_marker, start_idx)
            if end_idx != -1:
                old_card = html[start_idx:end_idx + len(end_card_marker)]
                if old_card != clean_card:
                    html = html[:start_idx] + clean_card + html[end_idx + len(end_card_marker):]
                    changed = True

    return html, changed

def sanitize_post_content(raw_html: str, post_date_str: str = "") -> Tuple[str, List[str]]:
    """Runs full pipeline sanitization on post HTML."""
    fixes = []
    
    # 1. Standardize byline card
    html, byline_changed = clean_byline_card(raw_html, post_date_str)
    if byline_changed:
        fixes.append("standardized byline card to Team IPO Bulletin -> /about-us/")
        
    # 2. Run prepublish_gate auto_fix
    html, auto_fixes = auto_fix(html)
    fixes.extend(auto_fixes)
    
    # 3. Defensive scrub of any lingering personal names or author URLs
    for name in ["Raj Verma", "Raj K Verma", "Raj K. Verma"]:
        if name in html:
            html = html.replace(name, "Team IPO Bulletin")
            fixes.append(f"scrubbed residual name '{name}'")
            
    if "/author/" in html:
        import re
        html = re.sub(r'https?://ipobulletin\.com/author/[a-zA-Z0-9_\-]+/?', 'https://ipobulletin.com/about-us/', html)
        fixes.append("rewrote remaining /author/ links to /about-us/")

    return html, fixes

def fetch_posts(headers: Dict[str, str], limit: int = 0) -> List[Dict[str, Any]]:
    """Fetches posts from WP REST API."""
    all_posts = []
    page = 1
    per_page = 50
    
    print(f"[FETCH] Retrieving posts from {WP_URL}...")
    while True:
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page={per_page}&page={page}&status=publish,draft&context=edit"
        res = requests.get(url, headers=headers, timeout=30)
        if res.status_code == 400:  # Page out of bounds
            break
        res.raise_for_status()
        batch = res.json()
        if not batch or not isinstance(batch, list):
            break
        all_posts.extend(batch)
        print(f"[FETCH] Fetched page {page} ({len(all_posts)} posts total)")
        page += 1
        if limit > 0 and len(all_posts) >= limit:
            all_posts = all_posts[:limit]
            break
            
    print(f"[FETCH] Complete: retrieved {len(all_posts)} total posts.")
    return all_posts

def main():
    parser = argparse.ArgumentParser(description="Depersonalize and sanitize live WordPress posts.")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Dry run mode (default: True)")
    parser.add_argument("--execute", action="store_true", default=False, help="Execute updates on WordPress")
    parser.add_argument("--backup", action="store_true", default=False, help="Save original JSON backups to data/backups/")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of posts to process")
    args = parser.parse_args()

    # If --execute is specified, turn off dry-run
    is_dry_run = not args.execute
    
    mode_str = "DRY-RUN (Simulated)" if is_dry_run else "LIVE EXECUTION (Updating WordPress)"
    print("=" * 70)
    print(f"  IPOBULLETIN POST DEPERSONALIZER & COMPLIANCE SANITIZER")
    print(f"  Mode   : {mode_str}")
    print(f"  Backup : {'Enabled' if args.backup else 'Disabled'}")
    print(f"  Limit  : {args.limit if args.limit > 0 else 'All posts'}")
    print("=" * 70)

    headers = get_auth_headers()
    posts = fetch_posts(headers, limit=args.limit)

    if args.backup:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        backup_batch_file = BACKUP_DIR / f"posts_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(backup_batch_file, "w", encoding="utf-8") as bf:
            json.dump([{"id": p.get("id"), "title": p.get("title", {}).get("raw", ""), "content": p.get("content", {}).get("raw", "")} for p in posts], bf, indent=2)
        print(f"[BACKUP] Full backup of {len(posts)} posts saved to: {backup_batch_file}")

    report_lines = [
        "# Depersonalization & Compliance Audit Report",
        f"- **Generated At:** {datetime.now().strftime('%Y-%m-%d %I:%M:%S %p IST')}",
        f"- **Execution Mode:** {mode_str}",
        f"- **Total Posts Evaluated:** {len(posts)}",
        "",
        "## Summary of Findings & Modifications",
        ""
    ]

    modified_count = 0
    clean_count = 0
    fix_stats = {}

    for post in posts:
        pid = post.get("id")
        title = post.get("title", {}).get("raw") or post.get("title", {}).get("rendered", f"Post {pid}")
        date_str = (post.get("date") or "")[:10]
        link = post.get("link", f"{WP_URL}/?p={pid}")
        raw_content = post.get("content", {}).get("raw", "")
        if not raw_content:
            raw_content = post.get("content", {}).get("rendered", "")

        new_content, fixes = sanitize_post_content(raw_content, date_str)

        if fixes:
            modified_count += 1
            for f in fixes:
                fix_stats[f] = fix_stats.get(f, 0) + 1

            report_lines.append(f"### Post {pid}: [{title}]({link})")
            report_lines.append(f"- **Status:** Needs update")
            report_lines.append(f"- **Fixes applied ({len(fixes)}):**")
            for f in fixes:
                report_lines.append(f"  - {f}")
            report_lines.append("")

            if not is_dry_run:
                # Execute live update
                update_url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}"
                up_res = requests.post(update_url, headers=headers, json={"content": new_content}, timeout=30)
                if up_res.status_code == 200:
                    print(f"[OK] Updated Post {pid}: {title[:50]}")
                else:
                    print(f"[ERROR] Failed Post {pid}: HTTP {up_res.status_code} - {up_res.text[:100]}")
        else:
            clean_count += 1

    report_lines.insert(6, f"- **Posts Needing Modification:** {modified_count}")
    report_lines.insert(7, f"- **Posts Already Clean:** {clean_count}")
    report_lines.insert(8, "")
    report_lines.insert(9, "### Breakdown of Applied Fixes:")
    for f_name, count in sorted(fix_stats.items(), key=lambda x: -x[1]):
        report_lines.insert(10, f"- {f_name}: {count} post(s)")
    report_lines.insert(11, "")

    # Save report
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"\n[REPORT] Detailed audit report written to: {REPORT_FILE}")
    print(f"[SUMMARY] Total: {len(posts)} | Needs update: {modified_count} | Clean: {clean_count}")

if __name__ == "__main__":
    main()
