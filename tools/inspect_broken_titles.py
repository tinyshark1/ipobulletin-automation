import sys
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import json
import urllib.request
from config import WP_URL
from publisher.wp_client import get_auth_header

POST_IDS = [5549, 5590, 5578, 5633]

import sqlite3

def main():
    con = sqlite3.connect('data/published.db')
    cur = con.cursor()
    cur.execute('SELECT wp_post_id, title, entity, category FROM published_articles WHERE wp_post_id IN (5549, 5590, 5578, 5633)')
    print("Database records:")
    for r in cur.fetchall():
        print(f"  {r[0]}: {r[1]} | Entity: {r[2]} | Cat: {r[3]}")

    for pid in POST_IDS:
        req = urllib.request.Request(f"{WP_URL.rstrip('/')}/wp-json/wp/v2/posts/{pid}?context=edit&_fields=id,title,categories,slug,date,content",
                                     headers={**get_auth_header(), "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode())
                print(f"\nPost {pid}:")
                print("  Title (raw):", data.get("title", {}).get("raw"))
                raw_c = data.get("content", {}).get("raw", "")
                if pid == 5549:
                    print("  Key facts found:")
                    for m in re.finditer(r'(?:issue size|drhp|crore|fresh issue|₹\s*\d+)[^.\n<]*', raw_c, re.I):
                        s = m.group(0).strip()
                        if len(s) > 10:
                            print("   -", s[:100])
        except Exception as e:
            print(f"Error fetching {pid}: {e}")

if __name__ == "__main__":
    main()
