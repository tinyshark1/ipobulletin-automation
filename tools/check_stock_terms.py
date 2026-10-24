import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import urllib.request
import json
import urllib.parse
from publisher.wp_client import get_auth_header
from config import WP_URL

base = WP_URL.rstrip("/")
headers = {"Accept": "application/json", **get_auth_header()}

entities = ["hexaware", "hdb", "nsdl", "tata capital", "ather", "hyundai"]
for e in entities:
    url = f"{base}/wp-json/wp/v2/stocks?search={urllib.parse.quote(e)}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as r:
            terms = json.loads(r.read().decode())
            print(f"Search stock for '{e}': {len(terms)} terms found: {[t['name'] for t in terms]}")
    except Exception as ex:
        print(f"Error {e}: {ex}")
