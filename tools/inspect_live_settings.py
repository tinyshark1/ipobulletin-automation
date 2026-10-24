import os, requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

print("\n--- Querying wp-json/wp/v2/settings ---")
resp = requests.get(f"{WP_URL}/wp-json/wp/v2/settings", auth=auth)
if resp.status_code == 200:
    s = resp.json()
    print("Title:", s.get("title"))
    print("URL:", s.get("url"))
else:
    print(f"Settings status: {resp.status_code}")

# Let's inspect /author/raj-verma/ with different methods or request headers
req_url = f"{WP_URL}/author/raj-verma/"
r = requests.get(req_url, allow_redirects=False, headers={"User-Agent": "curl/8.4.0"})
print(f"\nGET {req_url}:")
print(f"Status: {r.status_code}")
for k, v in r.headers.items():
    print(f"  {k}: {v}")

# What about another author? e.g. /author/admin/ or /author/test/
for test_author in ["admin", "project2", "nonexistent"]:
    u = f"{WP_URL}/author/{test_author}/"
    r2 = requests.get(u, allow_redirects=False, headers={"User-Agent": "curl/8.4.0"})
    print(f"\nGET {u}: status={r2.status_code}, location={r2.headers.get('Location')}, redirect-by={r2.headers.get('X-Redirect-By')}")
