import requests
import json
import re
from bs4 import BeautifulSoup
from datetime import datetime

print("=" * 80)
print("LIVE SITE COMPREHENSIVE CROSS-CHECK: https://ipobulletin.com/")
print("=" * 80)

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# 1. Check Homepage & Theme
home_url = "https://ipobulletin.com/"
r_home = requests.get(home_url, headers=headers, timeout=10)
print(f"1. Homepage Status: HTTP {r_home.status_code}")

soup = BeautifulSoup(r_home.text, "html.parser")

# Detect active theme
theme_matches = re.findall(r"wp-content/themes/([^/]+)/", r_home.text)
active_theme = theme_matches[0] if theme_matches else "Unknown"
print(f"   Active Theme Directory: {active_theme}")

# Check theme stylesheet version
css_version = "Unknown"
style_links = soup.find_all("link", rel="stylesheet")
for link in style_links:
    href = link.get("href", "")
    if active_theme in href and "ver=" in href:
        m = re.search(r"ver=([^&]+)", href)
        if m:
            css_version = m.group(1)
print(f"   Theme Version in HTML: {css_version}")

# Check Ticker items
ticker_text = soup.find(class_="ticker-bar") or soup.find(class_="ticker-inner") or soup.find(class_="top-strip")
print(f"   Ticker Bar Element: {'PRESENT' if ticker_text else 'NOT FOUND'}")
if ticker_text:
    print(f"   Ticker Text Sample: {ticker_text.get_text(' | ', strip=True)[:150]}")

# Check Footer Columns
footer_el = soup.find("footer")
if footer_el:
    footer_headers = [h.get_text(strip=True) for h in footer_el.find_all(["h3", "h4", "h5"])]
    print(f"   Footer Headings ({len(footer_headers)}): {footer_headers}")
    print(f"   Footer Brand Col: {'PRESENT' if 'footer-brand-col' in r_home.text else 'NOT PRESENT'}")
else:
    print("   Footer: NOT FOUND")

# 2. Check /ads.txt
ads_url = "https://ipobulletin.com/ads.txt"
r_ads = requests.get(ads_url, headers=headers, timeout=10)
print(f"\n2. /ads.txt Status: HTTP {r_ads.status_code}")
print(f"   Content-Type: {r_ads.headers.get('Content-Type')}")
print(f"   Body Preview: {r_ads.text[:120].strip()}")

# 3. Check L1 / L2 Publisher Outcome Endpoint
outcome_url = "https://ipobulletin.com/wp-json/ipob-publisher/v1/outcome"
try:
    r_out = requests.get(outcome_url, headers=headers, timeout=10)
    print(f"\n3. Publisher Outcome Endpoint: HTTP {r_out.status_code}")
    if r_out.status_code == 200:
        data = r_out.json()
        print(f"   Latest Outcomes: {json.dumps(data, indent=2)[:300]}")
except Exception as e:
    print(f"\n3. Publisher Outcome Endpoint Error: {e}")

# 4. Check Latest Published Posts on Live Feed
posts_url = "https://ipobulletin.com/wp-json/wp/v2/posts?per_page=5"
try:
    r_posts = requests.get(posts_url, headers=headers, timeout=10)
    if r_posts.status_code == 200:
        posts = r_posts.json()
        print(f"\n4. Latest 5 Published Posts:")
        for p in posts:
            print(f"   - ID {p['id']}: '{p['title']['rendered']}' (Date: {p['date']})")
except Exception as e:
    print(f"\n4. Posts Feed Error: {e}")

# 5. Check Active Noindex on Sample Thin Posts
test_noindex_urls = [
    "https://ipobulletin.com/tag/gmp-today/",
    "https://ipobulletin.com/tag/upcoming-ipos-2026/",
]
print("\n5. Noindex Verification on Sample Tags:")
for u in test_noindex_urls:
    try:
        r = requests.get(u, headers=headers, timeout=8)
        has_meta_noindex = 'name="robots" content="noindex' in r.text
        has_header_noindex = 'noindex' in r.headers.get('X-Robots-Tag', '')
        print(f"   - {u}: HTTP {r.status_code} | Meta noindex: {has_meta_noindex} | Header: {has_header_noindex}")
    except Exception as e:
        print(f"   - {u}: Error {e}")

print("=" * 80)
