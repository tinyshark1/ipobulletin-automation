import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import urllib.request
import urllib.parse
from publisher.wp_client import get_auth_header
from config import WP_URL

base = WP_URL.rstrip("/")
headers = {"Accept": "application/json", **get_auth_header()}

hubs_to_check = [
    "ather-energy", "hexaware", "hyundai", "hdb"
]

print(f"Connecting to {base}...")

# 1. Fetch all ipos terms matching search
for term_query in hubs_to_check:
    url = f"{base}/wp-json/wp/v2/ipos?search={term_query}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            terms = json.loads(r.read().decode("utf-8"))
            print(f"\n--- Search 'ipos' for '{term_query}': found {len(terms)} terms ---")
            for t in terms:
                tid = t["id"]
                slug = t["slug"]
                name = t["name"]
                count = t["count"]
                link = t["link"]
                print(f"  Term ID: {tid} | Name: '{name}' | Slug: '{slug}' | Count in WP: {count} | Link: {link}")
                
                # Check posts tagged with this term
                post_url = f"{base}/wp-json/wp/v2/posts?ipos={tid}&_fields=id,title,date"
                p_req = urllib.request.Request(post_url, headers=headers)
                with urllib.request.urlopen(p_req, timeout=15) as pr:
                    posts = json.loads(pr.read().decode("utf-8"))
                    print(f"    REST /wp/v2/posts?ipos={tid} returned {len(posts)} posts:")
                    for p in posts[:3]:
                        print(f"      - #{p['id']}: {p['title']['rendered']}")
    except Exception as e:
        print(f"Error querying {term_query}: {e}")

# 2. Check HTTP headers and content of live hub URLs
live_urls = [
    f"{base}/ipo/ather-energy-ipo/",
    f"{base}/ipo/hexaware-technologies-ipo/",
    f"{base}/ipo/hyundai-motor-ipo/",
    f"{base}/ipo/hdb-financial-services-ipo/",
]

print("\n--- Checking Live Hub Page URLs ---")
for lu in live_urls:
    try:
        req = urllib.request.Request(lu, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            code = r.status
            ls_cache = r.headers.get("x-litespeed-cache", "none")
            content = r.read().decode("utf-8", errors="replace")
            has_latest = "Latest on" in content
            has_follow = "Follow this IPO" in content
            article_links = [line.strip() for line in content.splitlines() if "ipob-hub-latest" in line or "/202" in line and "<a href=" in line]
            print(f"URL: {lu}")
            print(f"  Status: {code} | LiteSpeed Cache: {ls_cache} | 'Latest on' section: {has_latest} | 'Follow this IPO': {has_follow}")
            print(f"  Sample article links in HTML: {len(article_links)}")
    except Exception as e:
        print(f"URL: {lu} failed: {e}")
