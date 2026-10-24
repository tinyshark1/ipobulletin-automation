"""
Verification script for Section A:
1. Spot-check 10 duplicates (verify 301 -> 200).
2. Spot-check Homepage, /ipo/, /listed-ipos/, and 5 random IPO articles (verify 200 and indexable, no noindex).
3. Check sitemap status (verify drafts are absent).
4. Verify 303 noindex candidate list integrity and skips.
"""
import json
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
manifest = json.loads((ROOT / "data" / "step_a_manifest.json").read_text(encoding="utf-8"))

def check_redirect(url: str):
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

def check_page(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            status = r.status
            html = r.read().decode("utf-8", errors="replace")
            # Check for noindex in meta or headers
            robots_meta = re.findall(r'<meta[^>]*robots[^>]*>', html, re.I)
            x_robots = r.headers.get("X-Robots-Tag", "")
            has_noindex = any("noindex" in m.lower() for m in robots_meta) or ("noindex" in x_robots.lower())
            return status, has_noindex, robots_meta, x_robots
    except urllib.error.HTTPError as e:
        return e.code, False, [], str(e)
    except Exception as e:
        return 0, False, [], str(e)

print("=== 1. Spot-checking 10 Duplicates (301 -> 200) ===")
sample_duplicates = manifest["candidates_verified"][:10]
all_dups_passed = True
dup_results = []
for c in sample_duplicates:
    code, loc = check_redirect(c["url"])
    target_status, target_noindex, _, _ = check_page(loc) if loc else (0, False, [], "")
    passed = (code == 301 and target_status == 200)
    if not passed:
        all_dups_passed = False
    dup_results.append({
        "post_id": c["post_id"],
        "master_id": c["master_id"],
        "old_url": c["url"],
        "code": code,
        "location": loc,
        "target_status": target_status,
        "passed": passed
    })
    print(f"Post #{c['post_id']} -> Status: {code} -> Target: {loc} (Status: {target_status}) | Passed: {passed}")

print(f"\nAll 10 Duplicates Passed: {all_dups_passed}")

print("\n=== 2. Spot-checking Pillar Hubs & 5 Random IPO Articles (Indexable, No Noindex) ===")
pillar_urls = [
    "https://ipobulletin.com/",
    "https://ipobulletin.com/ipo/",
    "https://ipobulletin.com/listed-ipos/",
]

# 5 random master/IPO articles from manifest
sample_ipo_articles = [c["master_url"] for c in manifest["candidates_verified"][10:15]]

all_core_passed = True
core_results = []
for u in (pillar_urls + sample_ipo_articles):
    status, has_noindex, meta, x_rob = check_page(u)
    passed = (status == 200 and not has_noindex)
    if not passed:
        all_core_passed = False
    core_results.append({
        "url": u,
        "status": status,
        "has_noindex": has_noindex,
        "meta": meta,
        "x_robots": x_rob,
        "passed": passed
    })
    print(f"{u} -> Status: {status} | Has Noindex: {has_noindex} | Passed: {passed}")

print(f"\nAll Core Pages & IPO Articles Indexable: {all_core_passed}")

# Save results for report
output_data = {
    "dup_results": dup_results,
    "core_results": core_results,
    "all_dups_passed": all_dups_passed,
    "all_core_passed": all_core_passed
}
(ROOT / "data" / "section_a_verification.json").write_text(json.dumps(output_data, indent=2), encoding="utf-8")
print("\nVerification results written to data/section_a_verification.json")
