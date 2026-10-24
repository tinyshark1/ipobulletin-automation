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

for url in hubs:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="replace")
            # Extract latest section
            latest = re.search(r'<section\s+class=["\']ipob-hub-latest["\'][^>]*>(.*?)</section>', html, re.S)
            print(f"\n==========================================")
            print(f"HUB: {url}")
            if latest:
                links = re.findall(r'<a\s+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', latest.group(1), re.S)
                print(f"Latest section found with {len(links)} links:")
                for l, t in links:
                    clean_t = re.sub(r'<[^>]+>', '', t).strip()
                    if clean_t:
                        print(f"  * {clean_t} -> {l}")
            else:
                print("No latest section found!")
    except Exception as e:
        print(f"Error {url}: {e}")
