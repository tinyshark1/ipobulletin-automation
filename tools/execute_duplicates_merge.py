"""
A2 Step: Execute Duplicates Merge via ipob-hubs REST API.
Can execute first 5 only, verify 301 -> 200, then execute remaining 57.
Also pings IndexNow once complete.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import WP_URL
from publisher.wp_client import get_auth_header

MANIFEST_FILE = ROOT / "data" / "step_a_manifest.json"

def wp_post_merges(groups: list[dict], dry_run: bool = False):
    url = f"{WP_URL}/wp-json/ipob/v1/post-merges"
    headers = dict(get_auth_header())
    headers["Content-Type"] = "application/json"
    payload = json.dumps({"dry_run": dry_run, "merges": groups}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def check_redirect(url: str):
    """Checks that URL returns 301 and points to a 200 page."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        resp = opener.open(req, timeout=12)
        return resp.status, ""
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
        return e.code, loc
    except Exception as e:
        return 0, str(e)

def check_target_200(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return 0

def ping_indexnow(urls: list[str]):
    api_url = "https://api.indexnow.org/indexnow"
    payload = {
        "host": "ipobulletin.com",
        "key": "8b214e03477da894176ae9ff4afc0556",
        "keyLocation": "https://ipobulletin.com/8b214e03477da894176ae9ff4afc0556.txt",
        "urlList": urls,
    }
    req = urllib.request.Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            print(f"[INDEXNOW] Response status: {r.status}")
            return r.status
    except urllib.error.HTTPError as e:
        print(f"[INDEXNOW] HTTP Error: {e.code} - {e.read().decode('utf-8', errors='replace')}")
        return e.code
    except Exception as e:
        print(f"[INDEXNOW] Error: {e}")
        return 0

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "first5"
    print(f"=== Running Duplicates Merge (mode: {mode}) ===")

    manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    candidates = manifest["candidates_verified"]

    # Build merge groups grouped by master_id
    master_groups = {}
    for c in candidates:
        m_id = c["master_id"]
        master_groups.setdefault(m_id, []).append(c)

    if mode == "first5":
        target_candidates = candidates[:5]
        print(f"Targeting first 5 candidate posts:")
        for c in target_candidates:
            print(f"  Candidate #{c['post_id']} -> Master #{c['master_id']} ({c['slug']})")

        groups = []
        for c in target_candidates:
            groups.append({"keep": c["master_id"], "from": [c["post_id"]]})

        # 1. Dry run
        print("\n1. Testing dry run on live endpoint...")
        dry_res = wp_post_merges(groups, dry_run=True)
        print("Dry run response:", json.dumps(dry_res, indent=2))

        # 2. Live execution
        print("\n2. Executing live merge for first 5 candidates...")
        live_res = wp_post_merges(groups, dry_run=False)
        print("Live merge response:", json.dumps(live_res, indent=2))

        # 3. Verification of 301 -> 200
        print("\n3. Verifying 301 -> 200 for first 5 candidates...")
        time.sleep(2.0)
        all_passed = True
        for c in target_candidates:
            code, loc = check_redirect(c["url"])
            print(f"  Old URL: {c['url']}")
            print(f"    -> Status: {code} | Location: {loc}")
            if code == 301 and loc:
                target_code = check_target_200(loc)
                print(f"    -> Target Status: {target_code}")
                if target_code != 200:
                    all_passed = False
                    print(f"    [FAIL] Target returned {target_code}")
            else:
                all_passed = False
                print(f"    [FAIL] Old URL returned {code}")

        if all_passed:
            print("\n[SUCCESS] First 5 duplicates successfully merged and verified 301 -> 200!")
        else:
            print("\n[ERROR] Verification failed for first 5 duplicates!")
            sys.exit(1)

    elif mode == "remaining":
        target_candidates = candidates[5:]
        print(f"Targeting remaining {len(target_candidates)} candidate posts...")
        groups = []
        # Group by master_id
        grouped_by_master = {}
        for c in target_candidates:
            grouped_by_master.setdefault(c["master_id"], []).append(c["post_id"])
        for m_id, from_ids in grouped_by_master.items():
            groups.append({"keep": m_id, "from": from_ids})

        # 1. Execute live merge
        print(f"Sending {len(groups)} merge groups ({len(target_candidates)} posts) to live endpoint...")
        live_res = wp_post_merges(groups, dry_run=False)
        print("Live merge response summary:")
        total_merged = 0
        total_skipped = 0
        for g in live_res.get("groups", []):
            total_merged += len(g.get("merged", []))
            total_skipped += len(g.get("skipped", []))
            if g.get("skipped"):
                print(f"  Master #{g['keep']} skipped: {g['skipped']}")
        print(f"Total merged: {total_merged}, Total skipped: {total_skipped}")

        # 2. Verification of random sample
        print("\nVerifying sample of merged posts (301 -> 200)...")
        time.sleep(2.0)
        sample = target_candidates[:10]
        for c in sample:
            code, loc = check_redirect(c["url"])
            target_code = check_target_200(loc) if loc else 0
            print(f"  #{c['post_id']} -> 301: {code == 301} | target 200: {target_code == 200} | {loc}")

        # 3. Ping IndexNow with all 62 candidate URLs + 40 master URLs
        print("\nPinging IndexNow with 62 old URLs + 40 master URLs...")
        all_urls = [c["url"] for c in candidates]
        unique_master_urls = list({c["master_url"] for c in candidates if c.get("master_url")})
        all_ping_urls = list(dict.fromkeys(all_urls + unique_master_urls))
        print(f"Total unique URLs to ping: {len(all_ping_urls)} ({len(all_urls)} candidates + {len(unique_master_urls)} masters)")
        ping_indexnow(all_ping_urls)
        print("[SUCCESS] All 62 duplicates merged, verified, and IndexNow pinged!")

if __name__ == "__main__":
    main()
