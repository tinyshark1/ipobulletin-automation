import os
import requests
from dotenv import load_dotenv

load_dotenv()
wp_url = os.getenv("WP_URL", "https://ipobulletin.com").rstrip("/")
wp_user = os.getenv("WP_USER") or os.getenv("WORDPRESS_USER")
wp_app_pass = os.getenv("WP_APP_PASSWORD") or os.getenv("WORDPRESS_APP_PASSWORD") or os.getenv("WP_PASSWORD")

auth = (wp_user, wp_app_pass) if wp_user and wp_app_pass else None
resp = requests.get(f"{wp_url}/wp-json/wp/v2/themes/ipobulletin-v3.9.2", auth=auth)
print(f"Status: {resp.status_code}")
if resp.status_code == 200:
    print(resp.json())
