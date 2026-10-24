import os, requests, json
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

resp = requests.get(f"{WP_URL}/wp-json/wp/v2/widgets/custom_html-4", auth=auth)
if resp.status_code == 200:
    data = resp.json()
    print("Keys:", data.keys())
    print("Instance:", data.get("instance"))
    print("Rendered:", data.get("rendered")[:300])
