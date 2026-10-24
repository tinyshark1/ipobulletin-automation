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

# Posts to publish and tag
HUB_POSTS = {
    "ather-energy-ipo": {
        "term_id": 184,
        "posts": [4862, 4753, 752]
    },
    "hexaware-technologies-ipo": {
        "term_id": 204,
        "posts": [4881, 896]
    },
    "hyundai-motor-ipo": {
        "term_id": 153,
        "posts": [874, 541, 2326]
    },
    "hdb-financial-services-ipo": {
        "term_id": 203,
        "posts": [4872, 892]
    },
    "tata-capital-ipo": {
        "term_id": 119,
        "posts": [4758, 884, 363]
    }
}

print("[RESTORE] Publishing target posts and tagging to hub taxonomy terms...")
for slug, data in HUB_POSTS.items():
    term_id = data["term_id"]
    for pid in data["posts"]:
        url = f"{base}/wp-json/wp/v2/posts/{pid}"
        body = {
            "status": "publish",
            "ipos": [term_id]
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                res = json.loads(r.read().decode("utf-8"))
                print(f"  Post #{pid} updated -> status: {res.get('status')}, ipos: {res.get('ipos')}, title: {res.get('title', {}).get('raw', '')[:50]}")
        except Exception as e:
            print(f"  ERROR updating post #{pid}: {e}")

print("\n[VERIFY] Querying REST API for published posts per hub term...")
for slug, data in HUB_POSTS.items():
    term_id = data["term_id"]
    url = f"{base}/wp-json/wp/v2/posts?ipos={term_id}&per_page=10&_fields=id,title,status,date,link"
    req = urllib.request.Request(url, headers={"Accept": "application/json", **get_auth_header()})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            posts = json.loads(r.read().decode("utf-8"))
            print(f"\nHub '{slug}' (Term ID {term_id}) has {len(posts)} published posts:")
            for p in posts:
                print(f"  #{p['id']} [{p['status']}] {p.get('title', {}).get('rendered', '')}")
                print(f"    Link: {p.get('link')}")
    except Exception as e:
        print(f"  ERROR querying term {term_id}: {e}")
