import os, requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

# Let's check wp-json/wp/v2/settings
resp = requests.get(f"{WP_URL}/wp-json/wp/v2/settings", auth=auth)
if resp.status_code == 200:
    settings = resp.json()
    print("Settings keys:", list(settings.keys()))
else:
    print(f"Settings status: {resp.status_code}")
