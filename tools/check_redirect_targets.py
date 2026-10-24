import sqlite3
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "published.db"

con = sqlite3.connect(DB_FILE)
con.row_factory = sqlite3.Row
cur = con.cursor()

entities = ["Tata Capital", "Ather Energy", "Shah Investor", "AssetGro"]
for ent in entities:
    cur.execute(f"SELECT wp_post_id, title, source_url, published_at FROM published_articles WHERE title LIKE '%{ent}%' ORDER BY published_at ASC")
    rows = cur.fetchall()
    print(f"\n=== Entity: {ent} ({len(rows)} posts) ===")
    for r in rows:
        print(f"  #{r['wp_post_id']} [{r['published_at']}]: {r['title']}")
        print(f"       URL: {r['source_url']}")
