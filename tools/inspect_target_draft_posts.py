import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import urllib.request
from publisher.wp_client import get_auth_header
from config import WP_URL

base = WP_URL.rstrip("/")
headers = {"Accept": "application/json", **get_auth_header()}

post_ids = [4862, 4753, 752, 4881, 896, 874, 541, 2326, 4872, 892, 4758, 884, 363]

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

for pid in post_ids:
    url = f"{base}/wp-json/wp/v2/posts/{pid}?context=edit"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            p = json.loads(r.read().decode("utf-8"))
            print(f"ID {p['id']}: status={p['status']}, date={p['date'][:10]}, slug={p['slug']}, title={p['title']['raw']}, ipos={p.get('ipos')}")
    except urllib.error.HTTPError as e:
        print(f"ID {pid}: HTTP {e.code}")
    except Exception as e:
        print(f"ID {pid}: {e}")
