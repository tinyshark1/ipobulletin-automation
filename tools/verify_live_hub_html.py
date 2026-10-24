import urllib.request
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

hubs = [
    "https://ipobulletin.com/ipo/ather-energy-ipo/",
    "https://ipobulletin.com/ipo/hexaware-technologies-ipo/",
    "https://ipobulletin.com/ipo/hyundai-motor-ipo/",
    "https://ipobulletin.com/ipo/hdb-financial-services-ipo/",
    "https://ipobulletin.com/ipo/tata-capital-ipo/"
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache"
}

for url in hubs:
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="replace")
            print(f"\n==========================================")
            print(f"URL: {url}")
            print(f"Status Code: {r.status}")
            
            # Check meta robots
            robots = re.findall(r'<meta\s+name=["\']robots["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            print(f"Robots meta: {robots}")
            
            # Check articles section
            articles = re.findall(r'<article[^>]*>.*?</article>', html, re.S)
            post_links = re.findall(r'<h[234][^>]*>\s*<a\s+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.S)
            
            print(f"Articles found: {len(articles)}")
            print(f"Headings with links found: {len(post_links)}")
            for link, title in post_links[:5]:
                clean_title = re.sub(r'<[^>]+>', '', title).strip()
                print(f"  - {clean_title} ({link})")
                
            # Check if "Follow this IPO" box exists
            has_follow = "Follow this IPO" in html or "ipob-hubs-follow" in html or "follow-box" in html
            print(f"Has Follow Box: {has_follow}")
    except Exception as e:
        print(f"ERROR fetching {url}: {e}")
