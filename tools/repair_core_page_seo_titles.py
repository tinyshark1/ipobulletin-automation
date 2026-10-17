"""
Tool to synchronize WordPress Core Page Titles to concise SEO Display Standards (50-60 char target).
Usage:
  python tools/repair_core_page_seo_titles.py --dry-run
  python tools/repair_core_page_seo_titles.py --execute
"""

import sys
import json
import argparse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import WP_URL
from publisher.wp_client import get_auth_header

PAGE_TITLE_FIXES = {
    14: "Upcoming IPOs 2026: Dates & Price Bands",
    15: "Open IPOs Today: Live Bidding & Dates",
    16: "IPO GMP Today: Grey Market Premium & Gains",
    17: "Recently Listed IPOs: Listing Price & Gains",
    1235: "Check IPO Allotment Status Online",
    1693: "IPO Calendar 2026: Issue & Listing Dates",
    11: "About Us: India's IPO Research Desk",
    12: "Contact Us: Editorial & Data Desk",
    13: "Live Indian Stock Market Indices Today",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Apply updates to live WordPress pages")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Preview updates without changing live pages")
    args = parser.parse_args()

    execute_mode = args.execute

    print("=" * 70)
    print("  WORDPRESS CORE PAGE SEO TITLE SYNCHRONIZER")
    print(f"  Mode: {'EXECUTE (Live)' if execute_mode else 'DRY RUN (Preview)'}")
    print("=" * 70)

    headers = {
        **get_auth_header(),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    base = WP_URL.rstrip("/")

    for page_id, new_title in PAGE_TITLE_FIXES.items():
        url = f"{base}/wp-json/wp/v2/pages/{page_id}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                page_data = json.loads(r.read().decode())
                slug = page_data.get("slug")
                old_title = page_data.get("title", {}).get("rendered")
                title_tag_preview = f"{new_title} - IPO Bulletin"
                print(f"\nPage ID {page_id} (/{slug}/):")
                print(f"  Current Title : '{old_title}' ({len(old_title)} chars)")
                print(f"  Target Title  : '{new_title}' ({len(new_title)} chars)")
                print(f"  <title> Tag   : '{title_tag_preview}' ({len(title_tag_preview)} chars)")

                if execute_mode:
                    patch_payload = json.dumps({"title": new_title}).encode("utf-8")
                    patch_req = urllib.request.Request(url, data=patch_payload, headers=headers, method="POST")
                    with urllib.request.urlopen(patch_req, timeout=15) as patch_resp:
                        res = json.loads(patch_resp.read().decode())
                        updated = res.get("title", {}).get("rendered")
                        print(f"  [UPDATED] Successfully updated to: {updated}")
                else:
                    print("  [DRY RUN] Would update page title in WordPress.")
        except Exception as e:
            print(f"  [ERROR] Page {page_id}: {e}")


if __name__ == "__main__":
    main()
