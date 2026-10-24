import requests
import json

headers = {"User-Agent": "Mozilla/5.0"}
url = "https://ipobulletin.com/wp-json/wp/v2/posts?per_page=10"
r = requests.get(url, headers=headers, timeout=10)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    posts = r.json()
    print("Latest 10 posts:")
    for p in posts:
        print(f"ID {p['id']}: '{p['title']['rendered']}' (Date: {p['date']})")
