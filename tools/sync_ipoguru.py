"""
Tool to synchronize IPO Guru data into data/ipoguru_cache.json.
Respects daily call limits (max 8 calls/day) and 60-second rate limit guard.
"""
import argparse
import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from research.ipoguru_client import sync_ipoguru, load_cache, get_cache_metadata

def main():
    parser = argparse.ArgumentParser(description="Synchronize IPO Guru API v2 data into local cache.")
    parser.add_argument("--slugs", nargs="*", default=None, help="Optional IPO slugs for detailed subscription lookup")
    parser.add_argument("--dry-run", action="store_true", help="Print cache status and exit without calling API")
    args = parser.parse_args()

    meta = get_cache_metadata()
    print("=== IPO GURU CACHE STATUS ===")
    print(f"Date: {meta.get('call_date_ist')}")
    print(f"Calls Used Today: {meta.get('calls_today', 0)} / {meta.get('daily_limit', 8)}")
    print(f"Last Call: {meta.get('last_call_timestamp')}")
    print(f"Source: {meta.get('source')}")
    print(f"Attribution: {meta.get('attribution_notice')}")

    if args.dry_run:
        print("[INFO] Dry run enabled; no API calls executed.")
        return 0

    print("\n[INFO] Starting sync...")
    updated_cache = sync_ipoguru(detail_slugs=args.slugs)
    
    new_meta = updated_cache.get("_meta", {})
    gmp_count = len(updated_cache.get("gmp", []))
    ipos_count = len(updated_cache.get("ipos", []))
    subs_count = len(updated_cache.get("subscriptions", {}))

    print(f"\n[SUCCESS] Sync complete.")
    print(f"Cached Items: {gmp_count} GMP entries, {ipos_count} IPO entries, {subs_count} detailed subscriptions.")
    print(f"Calls Used Today: {new_meta.get('calls_today', 0)} / {new_meta.get('daily_limit', 8)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
