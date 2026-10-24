import sys
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    con = sqlite3.connect("data/published.db")
    cur = con.cursor()
    cur.execute("""
        SELECT wp_post_id, published_at, title
        FROM published_articles
        WHERE published_at >= '2026-10-10'
        ORDER BY wp_post_id DESC
    """)
    for r in cur.fetchall():
        print(f"{r[0]} | {r[1]} | {r[2]}")

if __name__ == "__main__":
    main()
