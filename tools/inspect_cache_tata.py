import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Check retire logs or backup files
for p in ROOT.glob("data/*retire*"):
    print("Found:", p)

for p in ROOT.glob("data/*draft*"):
    print("Found:", p)

# Check if there are other Ather or Tata posts in all_wp_posts_cache
cache_file = ROOT / "data" / "all_wp_posts_cache.json"
if cache_file.exists():
    posts = json.loads(cache_file.read_text(encoding="utf-8"))
    print("Searching cached published posts for 'ather' or 'tata' or 'capital'...")
    for p in posts:
        slug = p.get("slug", "")
        title = p.get("title", {}).get("rendered", "") if isinstance(p.get("title"), dict) else str(p.get("title"))
        link = p.get("link", "")
        if "ather" in slug or "ather" in title.lower():
            print(f"CACHE ATHER: {p.get('id')} -> {slug} ({link})")
        if "tata" in slug or "tata" in title.lower():
            print(f"CACHE TATA: {p.get('id')} -> {slug} ({link})")
