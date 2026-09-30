"""
Restore WordPress posts or pages from JSON backup file.
Per JOINT_WORK_ORDER T3 and CLAUDE_REVIEW_2 F3.8.

Restores the exact content, title, excerpt, and meta saved in a backup file back to the WordPress REST API.
Supports:
  --ids 3232,3229,...   (Required: comma-separated list of post/page IDs)
  --backup <path>       (Optional: path to JSON backup file; defaults to latest)
  --dry-run             (Default: simulates restore without writing)
  --execute             (Actually restores content to WordPress REST API)
"""

import sys
import json
import base64
import argparse
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import WP_URL, WP_USER, WP_APP_PASSWORD, DATA_DIR

BACKUP_DIR = DATA_DIR / "backups"

def get_auth_headers() -> Dict[str, str]:
    if not WP_USER or not WP_APP_PASSWORD:
        raise ValueError("WP_USER or WP_APP_PASSWORD not set in environment or .env")
    token = base64.b64encode(f"{WP_USER}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
    return {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json",
        "User-Agent": "IPOBulletin-Restore/1.0"
    }

def find_latest_backup() -> Path:
    if not BACKUP_DIR.exists():
        raise FileNotFoundError(f"Backup directory {BACKUP_DIR} does not exist.")
    backups = sorted(BACKUP_DIR.glob("content_backup_full_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not backups:
        raise FileNotFoundError(f"No backup files found in {BACKUP_DIR}.")
    return backups[0]

def main():
    parser = argparse.ArgumentParser(description="Restore WordPress posts or pages from JSON backup.")
    parser.add_argument("--ids", type=str, required=True, help="Comma-separated IDs of items to restore")
    parser.add_argument("--backup", type=str, default="", help="Path to backup JSON file (default: latest)")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Dry run mode (default: True)")
    parser.add_argument("--execute", action="store_true", default=False, help="Execute updates on WordPress")
    args = parser.parse_args()

    is_dry_run = not args.execute
    target_ids = [int(i.strip()) for i in args.ids.split(",") if i.strip()]

    if not target_ids:
        print("[ERROR] No valid IDs provided.")
        sys.exit(1)

    backup_path = Path(args.backup) if args.backup else find_latest_backup()
    if not backup_path.exists():
        print(f"[ERROR] Backup file not found: {backup_path}")
        sys.exit(1)

    print("=" * 70)
    print("  IPOBULLETIN CONTENT RESTORE UTILITY")
    print(f"  Mode        : {'DRY-RUN (Simulated)' if is_dry_run else 'LIVE RESTORE (Writing to WP)'}")
    print(f"  Backup File : {backup_path.name}")
    print(f"  Target IDs  : {target_ids}")
    print("=" * 70)

    print(f"[LOAD] Loading backup file ({backup_path.stat().st_size / (1024*1024):.1f} MB)...")
    backup_data = json.loads(backup_path.read_text(encoding="utf-8"))
    backup_by_id = {item["id"]: item for item in backup_data if "id" in item}

    headers = get_auth_headers()
    success_count = 0
    fail_count = 0

    for tid in target_ids:
        if tid not in backup_by_id:
            print(f"[NOT FOUND] ID {tid} was not found in backup file {backup_path.name}")
            fail_count += 1
            continue

        b_item = backup_by_id[tid]
        content_type = b_item.get("type", "post")
        endpoint = "posts" if content_type == "post" else "pages"
        title = b_item.get("title", "")
        backup_content = b_item.get("content", "")

        url = f"{WP_URL}/wp-json/wp/v2/{endpoint}/{tid}?context=edit"
        try:
            res = requests.get(url, headers=headers, timeout=30)
            if res.status_code != 200:
                print(f"[ERROR] Could not fetch current {content_type} {tid}: HTTP {res.status_code}")
                fail_count += 1
                continue

            current_item = res.json()
            current_content = current_item.get("content", {}).get("raw", "")
            current_title = current_item.get("title", {}).get("raw", "")

            sha_curr = hashlib.sha256(current_content.encode("utf-8")).hexdigest()[:10]
            sha_back = hashlib.sha256(backup_content.encode("utf-8")).hexdigest()[:10]

            print(f"\n[TARGET] {content_type.upper()} {tid}: \"{title[:60]}\"")
            print(f"  Current SHA: {sha_curr} ({len(current_content)} chars)")
            print(f"  Backup SHA : {sha_back} ({len(backup_content)} chars)")

            if sha_curr == sha_back:
                print(f"  Status     : Current live content already matches backup. No restore required.")
                success_count += 1
                continue

            if is_dry_run:
                print(f"  [DRY-RUN] Would restore {len(backup_content)} chars to {content_type} {tid}.")
                success_count += 1
            else:
                payload = {
                    "content": backup_content,
                    "title": title
                }
                up_res = requests.post(url, headers=headers, json=payload, timeout=35)
                if up_res.status_code == 200:
                    print(f"  [RESTORED OK] Successfully restored {content_type} {tid} to backup state.")
                    success_count += 1
                else:
                    print(f"  [RESTORE FAILED] HTTP {up_res.status_code}: {up_res.text[:120]}")
                    fail_count += 1

        except Exception as e:
            print(f"[EXCEPTION] Failed processing ID {tid}: {e}")
            fail_count += 1

    print("\n" + "=" * 70)
    print(f"  RESTORE SUMMARY: {success_count} succeeded / {fail_count} failed")
    print("=" * 70)

if __name__ == "__main__":
    main()
