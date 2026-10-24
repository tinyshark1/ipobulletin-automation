import os, requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

resp = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=auth)
if resp.status_code == 200:
    plugins = resp.json()
    for p in plugins:
        print(f"Plugin: {p.get('plugin')} | Name: {p.get('name')} | Status: {p.get('status')} | Version: {p.get('version')}")
else:
    print(f"Failed to fetch plugins: {resp.status_code}")
