import urllib.request
import json
import base64
import os
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("WORDPRESS_URL", "https://ipobulletin.com")
user = os.getenv("WORDPRESS_USER")
app_pwd = os.getenv("WORDPRESS_APP_PASSWORD")

headers = {"User-Agent": "Mozilla/5.0"}
if user and app_pwd:
    auth = base64.b64encode(f"{user}:{app_pwd}".encode()).decode()
    headers["Authorization"] = f"Basic {auth}"

req = urllib.request.Request(f"{url}/wp-json/wp/v2/posts?per_page=50", headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        posts = json.loads(resp.read().decode())
        print(f"Fetched {len(posts)} recent posts from WP:")
        for p in posts:
            t = p['title']['rendered']
            if any(k.lower() in t.lower() for k in ['nifty', 'sathya', 'anchor', 'it']):
                print(f"ID {p['id']}: {t} (slug: {p['slug']})")
except Exception as e:
    print("Error:", e)
