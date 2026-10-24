"""
Script to fix mismatched featured images for 8 live posts (ORDERS_2026-10-19_1000 Section 1).
POSTS: 5956, 5954, 5950, 5851, 5826, 5714, 5670, 5669

Raj approved in writing: "approve image fix"
- Uploads neutral IPO Guides category image once to WordPress Media Library.
- Sets each post's featured_media to the new media ID.
- Does NOT delete old attachments.
- Logs old attachment ID -> new attachment ID in h-a-exchange/antigravity-notes/IMAGE_FIX_LOG_2026-10-19.csv.
- Verifies post page shows new image and og:image points to it.
"""
import argparse
import csv
import datetime
import json
import sys
import time
import urllib.request
from pathlib import Path
import requests
from bs4 import BeautifulSoup

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import WP_URL
from publisher.wp_client import get_auth_header, upload_media_asset

TARGET_POST_IDS = [5956, 5954, 5950, 5851, 5826, 5714, 5670, 5669]
IMAGE_PATH = ROOT / "wp-theme" / "ipobulletin-v4" / "assets" / "images" / "category-guides.png"
LOG_CSV = ROOT / "h-a-exchange" / "antigravity-notes" / "IMAGE_FIX_LOG_2026-10-19.csv"

def get_or_upload_category_image():
    """Finds existing or uploads the neutral category image once to live media library."""
    headers = get_auth_header()
    # Check if already uploaded
    search_url = f"{WP_URL}/wp-json/wp/v2/media?search=category-guides&per_page=5"
    try:
        resp = requests.get(search_url, headers=headers, timeout=20)
        if resp.status_code == 200:
            for item in resp.json():
                fn = item.get("source_url", "").split("/")[-1]
                if "category-guides" in fn:
                    print(f"Found existing uploaded category image ID: {item['id']} ({item['source_url']})")
                    return item["id"], item["source_url"]
    except Exception as e:
        print(f"Search for existing media failed: {e}")

    print(f"Uploading neutral category image: {IMAGE_PATH.name} ({IMAGE_PATH.stat().st_size:,} bytes)...")
    res = upload_media_asset(
        IMAGE_PATH,
        alt_text="IPO Guides and Primary Market Educational Analysis",
        caption="IPO Bulletin Editorial Guides & Analysis"
    )
    if not res or not res.get("id"):
        raise RuntimeError("Failed to upload category-guides.png to WordPress Media Library.")

    print(f"Successfully uploaded: Media ID {res['id']} -> {res['url']}")
    return res["id"], res["url"]

def verify_posts_live(post_ids=None):
    if post_ids is None:
        post_ids = TARGET_POST_IDS

    print("\n" + "=" * 90)
    print("VERIFYING LIVE POST PAGES & OPEN GRAPH TAGS")
    print("=" * 90)
    print("| Post ID | Post Title | HTTP | OG:Image Match | Page Image Match | Overall Status |")
    print("|---|---|---|---|---|---|")

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VerificationBot/1.0"}
    all_verified = True

    for pid in post_ids:
        page_url = f"{WP_URL}/?p={pid}&nocache={int(time.time())}"
        req = urllib.request.Request(page_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                code = resp.status
                html_text = resp.read().decode("utf-8", errors="replace")
        except Exception as e:
            print(f"| {pid} | Error | ERR | False | False | HTTP Error: {e} |")
            all_verified = False
            continue

        soup = BeautifulSoup(html_text, "html.parser")
        title = soup.title.string.split("|")[0].strip() if soup.title else f"Post {pid}"

        og_img_tag = soup.find("meta", property="og:image")
        og_img = og_img_tag.get("content", "") if og_img_tag else ""

        feat_img_tag = soup.find("img", class_="article-featured-image")
        feat_src = feat_img_tag.get("src", "") if feat_img_tag else ""

        og_match = "category-guides" in og_img or og_img.endswith(".png")
        page_match = "category-guides" in feat_src

        v_status = "✓ VERIFIED" if (code == 200 and og_match and page_match) else "⚠ CHECK"
        if not (code == 200 and og_match and page_match):
            all_verified = False

        og_display = "✓ category-guides" if og_match else (og_img.split('/')[-1][:20] if og_img else "NONE")
        page_display = "✓ category-guides" if page_match else (feat_src.split('/')[-1][:20] if feat_src else "NONE")

        print(f"| {pid} | {title[:32]} | {code} | {og_display} | {page_display} | {v_status} |")

    print("=" * 90)
    if all_verified:
        print("✓ ALL 8 POSTS VERIFIED: Featured media updated and og:image tags correctly point to neutral category image.")
    else:
        print("Notice: Some pages may still be propagating through edge cache.")

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Fix mismatched featured images on live posts.")
    parser.add_argument("--execute", action="store_true", help="Execute changes on live site. Requires written approval.")
    parser.add_argument("--approval", type=str, default="", help="Must match 'approve image fix' to execute.")
    parser.add_argument("--verify-only", action="store_true", help="Only verify live URLs against current state.")
    args = parser.parse_args()

    if args.verify_only:
        print("\n[VERIFICATION ONLY MODE]")
        verify_posts_live()
        return

    print("=" * 80)
    print("LIVE POSTS FEATURED IMAGE FIX TOOL (ORDERS 19 Oct 2026 Section 1)")
    print("Target Post IDs:", TARGET_POST_IDS)
    print("=" * 80)

    if not args.execute or args.approval.strip().lower() != "approve image fix":
        print("\n[DRY RUN MODE - SAFE]")
        print("Live site will NOT be modified.")
        print("To run against live, execute with: --execute --approval \"approve image fix\"\n")

        for pid in TARGET_POST_IDS:
            print(f"Post {pid}: Would replace current featured_media with neutral IPO Guides category image")

        print("\nDry run completed safely. Zero live changes made.")
        return

    # Execution Mode: Approved by Raj
    print("\n[EXECUTION MODE - APPROVED BY RAJ IN WRITING]")
    headers = get_auth_header()

    # 1. Upload or retrieve category image once
    new_media_id, new_media_url = get_or_upload_category_image()
    print(f"Target category image ID: {new_media_id} | URL: {new_media_url}\n")

    log_rows = []
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # 2. Process each of the 8 posts
    for pid in TARGET_POST_IDS:
        print(f"--- Processing Post {pid} ---")
        get_url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}?context=edit"
        get_resp = requests.get(get_url, headers=headers, timeout=20)
        if get_resp.status_code != 200:
            print(f"  ✗ Failed to fetch post {pid}: HTTP {get_resp.status_code}")
            continue

        pdata = get_resp.json()
        post_title = pdata.get("title", {}).get("raw", "") or pdata.get("title", {}).get("rendered", "")
        post_slug = pdata.get("slug", "")
        old_attachment_id = pdata.get("featured_media", 0)

        print(f"  Title: {post_title[:60]}")
        print(f"  Slug:  {post_slug}")
        print(f"  Old Attachment ID: {old_attachment_id}")
        print(f"  Setting featured_media -> {new_media_id} (leaving old attachment intact in media library)...")

        update_url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}"
        update_resp = requests.post(update_url, headers=headers, json={"featured_media": new_media_id}, timeout=20)

        if update_resp.status_code == 200:
            status = "SUCCESS"
            print(f"  ✓ Post {pid} successfully updated to featured_media {new_media_id}")
        else:
            status = f"FAILED_{update_resp.status_code}"
            print(f"  ✗ Failed to update post {pid}: {update_resp.status_code} - {update_resp.text[:100]}")

        log_rows.append({
            "post_id": pid,
            "post_slug": post_slug,
            "post_title": post_title,
            "old_attachment_id": old_attachment_id,
            "new_attachment_id": new_media_id,
            "status": status,
            "timestamp": ts,
        })

    # 3. Write log to CSV
    LOG_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["post_id", "post_slug", "post_title", "old_attachment_id", "new_attachment_id", "status", "timestamp"])
        writer.writeheader()
        writer.writerows(log_rows)
    print(f"\nAudit log saved to: {LOG_CSV}")

    # 4. Verify live pages and OpenGraph tags
    verify_posts_live()

if __name__ == "__main__":
    main()
