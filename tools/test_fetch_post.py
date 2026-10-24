import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests
from config import WP_URL
from publisher.wp_client import get_auth_header

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

headers = get_auth_header()
resp = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/3215", headers=headers)
print("Status:", resp.status_code)
if resp.status_code == 200:
    data = resp.json()
    print("ID:", data.get("id"))
    print("Slug:", data.get("slug"))
    print("Link:", data.get("link"))
    print("Status:", data.get("status"))
    print("Categories:", data.get("categories"))
    print("Tags:", data.get("tags"))
