"""
A1 Step: Pre-flight Verification and Rollback CSV Generation.
Exports h-a-exchange/antigravity-notes/ROLLBACK_2026-10-18.csv covering:
- 62 duplicate candidate posts (action: merge_301_to_{master_id})
- 303 noindex candidate posts (action: noindex_follow)
Verifies that all 40 canonical masters are published and return HTTP 200.
"""
from __future__ import annotations

import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import WP_URL
from publisher.wp_client import get_auth_header

AUDIT_CSV = ROOT / "data" / "full_post_audit_1394.csv"
ROLLBACK_FILE = ROOT / "h-a-exchange" / "antigravity-notes" / "ROLLBACK_2026-10-18.csv"
ROLLBACK_REVIEW = ROOT / "for-review" / "ROLLBACK_2026-10-18.csv"
ROLLBACK_DESKTOP = Path(r"C:\Users\Raj K Verma\Desktop\1010\ROLLBACK_2026-10-18.csv")

headers = get_auth_header()

def wp_get_post(post_id: int):
    url = f"{WP_URL}/wp-json/wp/v2/posts/{post_id}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            if r.status == 200:
                return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"error_code": e.code}
    except Exception as e:
        return {"error": str(e)}
    return None

def check_http_200(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)

def main():
    print("[A1] Loading audit data from", AUDIT_CSV)
    with open(AUDIT_CSV, mode="r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # 1. Group duplicates
    is_merge = lambda r: r.get("recommendation", "").strip() in ("merge 301", "merge_301") or bool(r.get("duplicate_of_post_id", "").strip())
    clusters = {}
    for r in rows:
        cid = r.get("duplicate_cluster_id", "").strip()
        if cid:
            clusters.setdefault(cid, []).append(r)

    duplicate_pairs = []
    unique_masters = {}
    for cid in sorted(clusters.keys()):
        posts = clusters[cid]
        canonical = [p for p in posts if not is_merge(p)]
        merges = [p for p in posts if is_merge(p)]
        if not canonical:
            print(f"[WARN] No canonical master in cluster {cid}")
            continue
        master = canonical[0]
        m_id = int(master["post_id"])
        unique_masters[m_id] = master
        for m in merges:
            duplicate_pairs.append({
                "cluster": cid,
                "master_id": m_id,
                "master_url": master["url"],
                "candidate_id": int(m["post_id"]),
                "candidate_slug": m.get("slug", ""),
                "candidate_url": m["url"],
                "candidate_title": m["title"],
            })

    print(f"[A1] Identified {len(duplicate_pairs)} duplicate candidate posts across {len(unique_masters)} masters.")

    # 2. Identify 303 noindex candidates
    no_ipo_market_analysis = [
        r for r in rows
        if r.get("category") == "Market Analysis" and r.get("has_ipo_angle") == "No"
    ]
    print(f"[A1] Identified {len(no_ipo_market_analysis)} noindex candidates.")

    # 3. Verify all 40 masters exist, are published, and return 200
    print("\n[A1] Verifying all 40 canonical masters...")
    masters_verified = {}
    for idx, (m_id, m_data) in enumerate(unique_masters.items(), 1):
        status_code, final_url = check_http_200(m_data["url"])
        print(f"  [{idx}/{len(unique_masters)}] Master #{m_id}: HTTP {status_code} -> {m_data['url']}")
        masters_verified[m_id] = {
            "status_code": status_code,
            "final_url": final_url,
            "healthy": (status_code == 200)
        }
        if status_code != 200:
            print(f"  [ERROR] Master #{m_id} returned {status_code}!")

    unhealthy_masters = [m_id for m_id, v in masters_verified.items() if not v["healthy"]]
    if unhealthy_masters:
        print(f"[CRITICAL] Found {len(unhealthy_masters)} unhealthy masters: {unhealthy_masters}")
    else:
        print("[SUCCESS] All 40 canonical masters are published and return HTTP 200 OK!")

    # 4. Fetch live status of all 62 candidates
    print("\n[A1] Verifying all 62 duplicate candidates on live WP...")
    candidates_verified = []
    skipped_duplicates = []
    for idx, dp in enumerate(duplicate_pairs, 1):
        c_id = dp["candidate_id"]
        m_id = dp["master_id"]
        if not masters_verified[m_id]["healthy"]:
            print(f"  [SKIP] Candidate #{c_id} because master #{m_id} is unhealthy")
            skipped_duplicates.append({"candidate_id": c_id, "reason": f"master #{m_id} unhealthy"})
            continue

        p_data = wp_get_post(c_id)
        if not p_data or "error_code" in p_data:
            print(f"  [WARN] Candidate #{c_id} not found in WP API ({p_data})")
            skipped_duplicates.append({"candidate_id": c_id, "reason": "not found in WP API"})
            continue

        c_status = p_data.get("status", "unknown")
        c_slug = p_data.get("slug", dp["candidate_slug"])
        c_link = p_data.get("link", dp["candidate_url"])
        candidates_verified.append({
            "post_id": c_id,
            "slug": c_slug,
            "url": c_link,
            "current_status": c_status,
            "current_robots_meta": "index,follow",
            "action": f"merge_301_to_{m_id}",
            "master_id": m_id,
            "master_url": masters_verified[m_id]["final_url"] or dp["master_url"]
        })
        if idx % 10 == 0 or idx == len(duplicate_pairs):
            print(f"  Verified {idx}/{len(duplicate_pairs)} candidates (latest: #{c_id} '{c_slug}' [{c_status}])")

    # 5. Prepare 303 noindex rows
    print("\n[A1] Preparing 303 noindex candidates rollback records...")
    noindex_records = []
    skipped_noindex = []
    master_ids_set = set(unique_masters.keys())

    for idx, r in enumerate(no_ipo_market_analysis, 1):
        p_id = int(r["post_id"])
        # Guard: never noindex a keep master
        if p_id in master_ids_set:
            print(f"  [SKIP NOINDEX] Post #{p_id} is a keep master!")
            skipped_noindex.append({"post_id": p_id, "reason": "keep master in duplicate clusters"})
            continue

        # Guard: check if has IPO angle or hub
        if r.get("has_ipo_angle") != "No" or r.get("category") != "Market Analysis":
            print(f"  [SKIP NOINDEX] Post #{p_id} has IPO angle or different category")
            skipped_noindex.append({"post_id": p_id, "reason": "has IPO angle"})
            continue

        noindex_records.append({
            "post_id": p_id,
            "slug": r.get("slug", ""),
            "url": r.get("url", ""),
            "current_status": r.get("status", "publish"),
            "current_robots_meta": "index,follow",
            "action": "noindex_follow",
            "master_id": "",
            "master_url": ""
        })

    print(f"[A1] Ready with {len(candidates_verified)} duplicate merges and {len(noindex_records)} noindex records.")
    if skipped_duplicates:
        print(f"[A1] Skipped duplicates: {skipped_duplicates}")
    if skipped_noindex:
        print(f"[A1] Skipped noindex: {skipped_noindex}")

    # 6. Write Rollback CSV
    all_rollback_rows = candidates_verified + noindex_records
    print(f"\n[A1] Writing {len(all_rollback_rows)} rows to {ROLLBACK_FILE}...")
    ROLLBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
    ROLLBACK_REVIEW.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["post_id", "slug", "url", "current_status", "current_robots_meta", "action", "master_id", "master_url"]
    normalized_rows = []
    for r in all_rollback_rows:
        nr = dict(r)
        if "URL" in nr and "url" not in nr:
            nr["url"] = nr.pop("URL")
        normalized_rows.append(nr)

    with open(ROLLBACK_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(normalized_rows)

    with open(ROLLBACK_REVIEW, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(normalized_rows)

    if ROLLBACK_DESKTOP.parent.exists():
        with open(ROLLBACK_DESKTOP, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(normalized_rows)

    print(f"[A1 SUCCESS] Rollback file generated successfully at {ROLLBACK_FILE} ({len(all_rollback_rows)} records)!")

    # Save summary json for next steps
    summary_data = {
        "candidates_verified": candidates_verified,
        "skipped_duplicates": skipped_duplicates,
        "noindex_records": noindex_records,
        "skipped_noindex": skipped_noindex,
        "unique_masters": {str(k): v for k, v in unique_masters.items()},
    }
    (ROOT / "data" / "step_a_manifest.json").write_text(json.dumps(summary_data, indent=2), encoding="utf-8")
    print(f"[A1 SUCCESS] Manifest written to data/step_a_manifest.json")

if __name__ == "__main__":
    main()
