"""
Editorial Data Corrections for Posts #5136, #5101, #5083.
Addresses ROADMAP Phase 3 Item 14:
- Post #5136 (DEE Development Engineers): Clarifies 188% order book / earnings surge vs stock price.
- Post #5101 (Zetwerk IPO): Fixes misleading 'Price Band' in title and adds unlisted status clarification.
- Post #5083 (ITC): Clarifies block deal participant disclosures.

Usage:
  python tools/editorial_data_corrections.py             # dry-run
  python tools/editorial_data_corrections.py --execute   # live update
"""

import argparse
import base64
import json
import re
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD, DATA_DIR

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CORRECTIONS = {
    5136: {
        "company": "DEE Development Engineers",
        "new_title": None,  # Keep title as is or optional
        "clarification": (
            "Public filing and earnings review indicates the 188% growth metric cited in market commentary "
            "pertains to year-over-year operational order book expansion and operating profit/EBITDA growth reported "
            "in audited financial statements, rather than cumulative secondary market share price appreciation. "
            "Investors should consult official BSE and NSE filings alongside the Red Herring Prospectus (RHP) for audited historical financials."
        ),
    },
    5101: {
        "company": "Zetwerk",
        "new_title": "Zetwerk IPO: Targeting $525M Issue, Valuation Metrics & Key Investor Outlook",
        "clarification": (
            "Zetwerk is an unlisted technology-driven contract manufacturing platform preparing for a proposed public offering. "
            "As of publication, no official price band has been declared by the company or registered with SEBI. "
            "Final issue price bands and bidding dates are established only in the Red Herring Prospectus (RHP) approved by SEBI. "
            "Pricing estimates cited herein reflect preliminary investment banking projections and secondary market commentary."
        ),
    },
    5083: {
        "company": "ITC Limited",
        "new_title": None,
        "clarification": (
            "Block deal activity referenced on October 8–9 reflects broader institutional portfolio adjustments across "
            "domestic mutual funds and international asset managers. Investors should consult official BSE and NSE "
            "bulk/block deal disclosures for verified transactional participant registries."
        ),
    },
}

def get_auth_header():
    if not WP_USER or not WP_APP_PASSWORD:
        raise ValueError("WP_USER or WP_APP_PASSWORD not set in environment or .env")
    token = base64.b64encode(f"{WP_USER}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
    return f"Basic {token}"

def fetch_post(pid: int):
    url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}?context=edit"
    req = urllib.request.Request(url, headers={
        "Authorization": get_auth_header(),
        "User-Agent": "IPOBulletin-Bot",
    })
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def build_note_html(text: str) -> str:
    return (
        '<div class="ipob-editorial-clarification" style="margin: 16px 0 20px 0; padding: 14px 18px; '
        'background: rgba(30, 41, 59, 0.75); border-left: 4px solid #3b82f6; border-radius: 6px; '
        'font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif; font-size: 0.88rem; '
        'color: #e2e8f0; line-height: 1.55;">\n'
        '  <strong style="color: #60a5fa; display: block; margin-bottom: 4px;">📢 Editorial Clarification (October 2026):</strong>\n'
        f'  <span>{text}</span>\n'
        '</div>\n'
    )

def inject_clarification(content: str, note_html: str) -> str:
    if "ipob-editorial-clarification" in content:
        # Already injected; replace existing note
        content = re.sub(
            r'<div class="ipob-editorial-clarification".*?</div>\n?',
            note_html,
            content,
            flags=re.DOTALL
        )
        return content

    # Look for the introductory disclaimer or dateline to insert immediately before the first substantive paragraph
    marker = '<p style="text-align: left;"><strong>MUMBAI'
    if marker in content:
        parts = content.split(marker, 1)
        return parts[0] + note_html + marker + parts[1]

    # Fallback: insert after first closing div of header metadata
    div_close = "</div>\n</div>\n"
    if div_close in content:
        parts = content.split(div_close, 1)
        return parts[0] + div_close + note_html + parts[1]

    # Fallback to prepending
    return note_html + content

def update_post(pid: int, title: str, content: str):
    url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}"
    payload = {
        "content": content,
    }
    if title:
        payload["title"] = title

    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data_bytes,
        headers={
            "Authorization": get_auth_header(),
            "Content-Type": "application/json",
            "User-Agent": "IPOBulletin-Bot",
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    parser = argparse.ArgumentParser(description="Apply editorial clarifications to posts 5136, 5101, 5083")
    parser.add_argument("--execute", action="store_true", help="Execute changes on live site")
    args = parser.parse_args()

    backups = {}
    backup_file = DATA_DIR / "editorial_corrections_backup.json"

    print("=" * 60)
    print(f"EDITORIAL DATA CORRECTIONS ({'LIVE EXECUTE' if args.execute else 'DRY RUN'})")
    print("=" * 60)

    for pid, corr in CORRECTIONS.items():
        print(f"\nProcessing Post #{pid} ({corr['company']})...")
        try:
            post = fetch_post(pid)
        except Exception as e:
            print(f"  [ERROR] Failed to fetch post #{pid}: {e}")
            continue

        orig_title = post.get("title", {}).get("raw") or post.get("title", {}).get("rendered", "")
        orig_content = post.get("content", {}).get("raw") or post.get("content", {}).get("rendered", "")

        backups[pid] = {
            "title": orig_title,
            "content": orig_content,
            "link": post.get("link"),
        }

        note_html = build_note_html(corr["clarification"])
        new_content = inject_clarification(orig_content, note_html)
        new_title = corr["new_title"] or orig_title

        print(f"  Original Title: {orig_title}")
        if corr["new_title"]:
            print(f"  New Title:      {new_title}")
        print(f"  Clarification:\n    {corr['clarification']}")

        if args.execute:
            try:
                res = update_post(pid, corr["new_title"], new_content)
                print(f"  [OK] Successfully updated post #{pid}: {res.get('link')}")
            except Exception as e:
                print(f"  [ERROR] Failed to update post #{pid}: {e}")
        else:
            print(f"  [DRY-RUN] Verified note insertion (length: {len(orig_content)} -> {len(new_content)} chars)")

    if args.execute:
        with open(backup_file, "w", encoding="utf-8") as f:
            json.dump(backups, f, indent=2)
        print(f"\n[OK] Backups saved to {backup_file}")
    else:
        print("\nDry run completed successfully. Run with --execute to apply.")

if __name__ == "__main__":
    main()
