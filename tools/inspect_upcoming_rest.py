import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

wp_url = os.getenv("WP_URL", "https://ipobulletin.com").rstrip("/")
wp_user = os.getenv("WP_USER") or os.getenv("WORDPRESS_USER")
wp_app_pass = os.getenv("WP_APP_PASSWORD") or os.getenv("WORDPRESS_APP_PASSWORD") or os.getenv("WP_PASSWORD")

headers = {}
auth = None
if wp_user and wp_app_pass:
    auth = (wp_user, wp_app_pass)

resp = requests.get(f"{wp_url}/wp-json/wp/v2/pages?slug=upcoming-ipos", auth=auth)
print(f"Status: {resp.status_code}")
pages = resp.json()
if pages:
    page = pages[0]
    print("ID:", page.get("id"))
    print("Title:", page.get("title", {}).get("rendered"))
    print("Template:", page.get("template"))
    print("Content:", page.get("content", {}).get("rendered")[:500])
else:
    print("Page not found via REST API")
