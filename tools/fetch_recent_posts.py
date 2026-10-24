"""Fetch the 22 most recent published posts from WordPress REST API and format them."""
import json
import urllib.request
import sys

sys.stdout.reconfigure(encoding="utf-8")
headers = {"User-Agent": "Mozilla/5.0"}
url = "https://ipobulletin.com/wp-json/wp/v2/posts?per_page=25&_fields=id,date,link,title,excerpt"
req = urllib.request.Request(url, headers=headers)

try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        posts = json.loads(resp.read().decode("utf-8-sig"))
        print(f"Fetched {len(posts)} posts from WordPress REST API.\n")
        print("| # | Post ID | Date (IST) | Current Title | URL |")
        print("|---|---|---|---|---|")
        for i, p in enumerate(posts[:22], 1):
            pid = p.get("id")
            pdate = p.get("date")
            title = p.get("title", {}).get("rendered", "").strip()
            link = p.get("link", "").strip()
            print(f"| {i} | {pid} | {pdate} | {title} | {link} |")
except Exception as e:
    print(f"Error fetching posts: {e}")
