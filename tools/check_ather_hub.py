import requests
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

headers = {"User-Agent": "Mozilla/5.0"}
url = "https://ipobulletin.com/ipo/ather-energy-limited-4/"
r = requests.get(url, headers=headers, timeout=10)
print(f"Ather Hub URL: {url} -> HTTP {r.status_code}")

posts_url = "https://ipobulletin.com/wp-json/wp/v2/posts?search=Ather&per_page=5"
r2 = requests.get(posts_url, headers=headers, timeout=10)
if r2.status_code == 200:
    for p in r2.json():
        print(f"Post {p['id']}: {p['title']['rendered']} ({p['link']})")
