import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import urllib.request
from publisher.wp_client import get_auth_header
from config import WP_URL

base = WP_URL.rstrip("/")
headers = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    **get_auth_header()
}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

POST_IDS = [4881, 4872, 4862, 4758, 4753, 2326, 896, 892, 884, 874, 752, 541, 363]

HUB_URLS = [
    f"{base}/ipo/ather-energy-ipo/",
    f"{base}/ipo/hexaware-technologies-ipo/",
    f"{base}/ipo/hyundai-motor-ipo/",
    f"{base}/ipo/hdb-financial-services-ipo/",
    f"{base}/ipo/tata-capital-ipo/"
]

print("[REVERT] Setting 13 posts back to draft status...")
post_links = []
for pid in POST_IDS:
    url = f"{base}/wp-json/wp/v2/posts/{pid}"
    body = {"status": "draft"}
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8"))
            link = res.get("link", "")
            if link:
                post_links.append(link)
            print(f"  Post #{pid} updated -> status: {res.get('status')}, title: {res.get('title', {}).get('raw', '')[:50]}")
    except Exception as e:
        print(f"  ERROR updating post #{pid}: {e}")

print("\n[PURGE] Sending PURGE requests to LiteSpeed Cache for posts and hubs...")
all_purge_urls = post_links + HUB_URLS
for p_url in all_purge_urls:
    try:
        req = urllib.request.Request(p_url, method="PURGE", headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=10) as r:
            print(f"  PURGE {p_url} -> HTTP {r.status}")
    except urllib.error.HTTPError as e:
        print(f"  PURGE {p_url} -> HTTP {e.code}")
    except Exception as e:
        print(f"  PURGE {p_url} -> {e}")

print("\n[VERIFY] Checking that posts are drafts and terms have 0 published posts...")
all_draft = True
for pid in POST_IDS:
    url = f"{base}/wp-json/wp/v2/posts/{pid}?context=edit"
    req = urllib.request.Request(url, headers={"Accept": "application/json", **get_auth_header()})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8"))
            status = res.get("status")
            if status != "draft":
                all_draft = False
                print(f"  WARNING: Post #{pid} status is {status} (not draft!)")
            else:
                print(f"  Post #{pid} is verified as 'draft'")
    except Exception as e:
        print(f"  ERROR verifying post #{pid}: {e}")

terms = [184, 204, 153, 203, 119]
for tid in terms:
    url = f"{base}/wp-json/wp/v2/posts?ipos={tid}&per_page=5"
    req = urllib.request.Request(url, headers={"Accept": "application/json", **get_auth_header()})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            posts = json.loads(r.read().decode("utf-8"))
            print(f"  Term ID {tid}: {len(posts)} published posts")
    except Exception as e:
        print(f"  ERROR checking term {tid}: {e}")

if all_draft:
    print("\n[SUCCESS] All 13 posts are confirmed in 'draft' status.")
