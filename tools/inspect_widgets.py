"""Inspect active WordPress widgets to locate any schema or brand authority widgets."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

resp = requests.get(f"{WP_URL}/wp-json/wp/v2/widgets", auth=auth)
if resp.status_code == 200:
    widgets = resp.json()
    print(f"Total widgets: {len(widgets)}")
    for w in widgets:
        raw = w.get("rendered", "") or str(w.get("instance", {}))
        print(f"Widget ID: {w.get('id')} | Sidebar: {w.get('sidebar')} | Has schema: {'ipob-brand-authority-schema' in raw}")
        if 'ipob-brand-authority-schema' in raw or 'schema' in raw.lower():
            print(f"Content preview: {raw[:200]}")
else:
    print(f"Failed to fetch widgets: {resp.status_code}")
