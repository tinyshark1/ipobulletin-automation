import os, requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

# Check AIOSEO REST API
print("--- Checking AIOSEO endpoints ---")
for endpoint in [
    "aioseo/v1/options",
    "aioseo/v1/redirects",
    "redirection/v1/redirect",
]:
    r = requests.get(f"{WP_URL}/wp-json/{endpoint}", auth=auth)
    print(f"{endpoint}: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"  Keys: {list(data.keys()) if isinstance(data, dict) else len(data)}")
        if endpoint == "aioseo/v1/options":
            search_app = data.get("searchAppearance", {})
            print("  searchAppearance keys:", list(search_app.keys()))
            archives = search_app.get("archives", {})
            print("  archives:", archives)
        elif endpoint == "aioseo/v1/redirects":
            print("  redirects sample:", str(data)[:300])
        elif endpoint == "redirection/v1/redirect":
            print("  redirection sample:", str(data)[:300])
