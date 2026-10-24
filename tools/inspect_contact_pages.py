import urllib.request
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

for slug in ["contact-us", "contact-us-2"]:
    url = f"https://ipobulletin.com/wp-json/wp/v2/pages?slug={slug}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req).read().decode())
    p = data[0]
    print(f"=== {slug} (ID: {p['id']}, Date: {p['date']}, Status: {p['status']}) ===")
    print("Title:", p["title"]["rendered"])
    print("Link:", p.get("link"))
    print("Content (first 400 chars):\n", p["content"]["rendered"][:400])
    print("-" * 60)
