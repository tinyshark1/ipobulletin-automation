import json
import urllib.request
import urllib.parse
import sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


def query_wp(query):
    url = f"https://ipobulletin.com/wp-json/wp/v2/posts?search={urllib.parse.quote(query)}&per_page=5"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data
    except Exception as e:
        print(f"Error querying {query}: {e}")
        return []

def check_status(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.url
    except urllib.error.HTTPError as e:
        return e.code, url
    except Exception as e:
        return str(e), url

print("=== Checking Ather Energy ===")
posts = query_wp("Ather Energy")
for p in posts:
    print(f"ID: {p['id']}, Title: {p['title']['rendered']}")
    print(f"  Permalink: {p['link']}")
    st, final_url = check_status(p['link'])
    print(f"  HTTP Status: {st}")

print("\n=== Checking Tata Capital ===")
posts = query_wp("Tata Capital")
for p in posts:
    print(f"ID: {p['id']}, Title: {p['title']['rendered']}")
    print(f"  Permalink: {p['link']}")
    st, final_url = check_status(p['link'])
    print(f"  HTTP Status: {st}")

print("\n=== Checking Tata Sons ===")
posts = query_wp("Tata Sons")
for p in posts:
    print(f"ID: {p['id']}, Title: {p['title']['rendered']}")
    print(f"  Permalink: {p['link']}")
    st, final_url = check_status(p['link'])
    print(f"  HTTP Status: {st}")
