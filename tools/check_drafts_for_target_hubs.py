import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import urllib.request
from publisher.wp_client import get_auth_header
from config import WP_URL

base = WP_URL.rstrip("/")
headers = {"Accept": "application/json", **get_auth_header()}

targets = ["ather", "hexaware", "hyundai", "hdb", "tata capital"]

import urllib.parse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

for t in targets:
    url = f"{base}/wp-json/wp/v2/posts?search={urllib.parse.quote(t)}&status=any&per_page=50&_fields=id,title,status,date,ipos"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            posts = json.loads(r.read().decode("utf-8"))
            print(f"\nTarget '{t}': found {len(posts)} posts (any status):")
            for p in posts:
                print(f"  #{p['id']} [{p['status']}] ({p['date'][:10]}): {p['title']['rendered']} | ipos: {p.get('ipos')}")
    except Exception as e:
        print(f"Error for {t}: {e}")
