import os, requests, json, re
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

r = requests.get(f"{WP_URL}/wp-json/aioseo/v1/options", auth=auth)
if r.status_code == 200:
    data = r.json().get("options", {})
    print("Top-level option keys:", list(data.keys()))
    # search for author
    data_str = json.dumps(data)
    for m in re.finditer(r'author', data_str, re.IGNORECASE):
        start = max(0, m.start() - 100)
        end = min(len(data_str), m.end() + 150)
        print("\nMatch in AIOSEO options:")
        print(data_str[start:end])
