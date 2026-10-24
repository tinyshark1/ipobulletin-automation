import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 1. Search all_wp_posts_cache.json
cache_file = ROOT / "data" / "all_wp_posts_cache.json"
if cache_file.exists():
    data = json.loads(cache_file.read_text(encoding="utf-8"))
    print(f"Total posts in cache: {len(data)}")
    for p in data:
        t = p.get("title", {}).get("rendered", "") if isinstance(p.get("title"), dict) else str(p.get("title", ""))
        l = p.get("link", "")
        slug = p.get("slug", "")
        if "ather" in t.lower() or "ather" in slug.lower():
            print(f"Ather match: ID={p.get('id')}, title={t}, link={l}")
        if "tata capital" in t.lower() or "tata-capital" in slug.lower():
            print(f"Tata Capital match: ID={p.get('id')}, title={t}, link={l}")

# 2. Search published.db if exists
db_file = ROOT / "data" / "published.db"
if db_file.exists():
    print("Checking published.db...")
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    for row in c.execute("SELECT id, title, url FROM posts WHERE title LIKE '%ather%' OR title LIKE '%tata capital%'"):
        print(f"DB match: {row}")
