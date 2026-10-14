import json
import sys
import urllib.request
sys.path.insert(0, ".")
from config import WP_URL
from publisher.wp_client import get_auth_header

req = urllib.request.Request(
    f"{WP_URL.rstrip('/')}/wp-json/ipob/v1/post-merges",
    data=json.dumps({"merges": [{"keep": 5049, "from": [5164]}], "dry_run": True}).encode(),
    method="POST",
    headers={**get_auth_header(), "Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.loads(r.read().decode("utf-8"))
        print("Dry run result:")
        print(json.dumps(res, indent=2))
except Exception as e:
    print(f"Error: {e}")
