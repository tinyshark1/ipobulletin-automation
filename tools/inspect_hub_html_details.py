import urllib.request
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

url = "https://ipobulletin.com/ipo/ather-energy-ipo/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
with urllib.request.urlopen(req) as r:
    html = r.read().decode("utf-8", errors="replace")
    print(f"HTML Length: {len(html)}")
    
    # Check headers
    print("Response headers:")
    for k, v in r.headers.items():
        if "cache" in k.lower() or "litespeed" in k.lower() or "server" in k.lower():
            print(f"  {k}: {v}")
            
    # Find all links to posts
    links = re.findall(r'href=["\'](https://ipobulletin\.com/[^"\']+)["\']', html)
    print(f"\nLinks found: {len(links)}")
    post_links = [l for l in links if any(seg in l for seg in ["/ipo-news-analysis/", "/market-analysis/", "/listing-day-reviews/", "/financial-results/"])]
    print(f"Post links found ({len(post_links)}):")
    for l in set(post_links):
        print(f"  {l}")

    # Print article snippet
    articles = re.findall(r'<article[^>]*>(.*?)</article>', html, re.S)
    for idx, a in enumerate(articles):
        print(f"\n--- Article {idx+1} snippet ---")
        print(a[:500])
