import os
import requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

resp = requests.get(f"{WP_URL}/wp-json/", auth=auth)
if resp.status_code == 200:
    routes = resp.json().get("routes", {})
    print(f"Total routes: {len(routes)}")
    for r in sorted(routes.keys()):
        if any(k in r for k in ["ipob", "merges", "post", "settings", "option"]):
            print("  Route:", r)
else:
    print("Error fetching routes:", resp.status_code)
