import requests
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

headers = {"User-Agent": "Mozilla/5.0"}
url = "https://ipobulletin.com/wp-json/wp/v2/media?per_page=5"
r = requests.get(url, headers=headers, timeout=10)
print(f"Media API Status: {r.status_code}")
if r.status_code == 200:
    for m in r.json():
        print(f"Media {m['id']}: {m.get('title', {}).get('rendered')} - {m.get('source_url')} (Date: {m.get('date')})")
