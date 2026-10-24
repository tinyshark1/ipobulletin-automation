"""Fetch WordPress posts 5488, 5456, 5435 to inspect their current titles and slugs."""
import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")

auth = (WP_USER, WP_PASS)

for pid in [5488, 5456, 5435]:
    url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}"
    resp = requests.get(url, auth=auth)
    if resp.status_code == 200:
        data = resp.json()
        print(f"ID: {pid}")
        print(f"  Title: {data.get('title', {}).get('raw') or data.get('title', {}).get('rendered')}")
        print(f"  Slug: {data.get('slug')}")
        print(f"  Link: {data.get('link')}")
    else:
        print(f"ID: {pid} failed: {resp.status_code}")
