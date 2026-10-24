import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import requests
from config import WP_URL
from publisher.wp_client import get_auth_header

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

headers = get_auth_header()
resp = requests.get(f"{WP_URL}/wp-json/ipob/v1/post-merges", headers=headers)
print("GET /wp-json/ipob/v1/post-merges status:", resp.status_code)
try:
    data = resp.json()
    print("Current merges in DB:", len(data.get("merges", {})))
    print("Sample keys:", list(data.get("merges", {}).keys())[:5])
except Exception as e:
    print("Response text:", resp.text[:300])
