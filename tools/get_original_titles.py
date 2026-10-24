import sqlite3
from pathlib import Path

db_path = Path("data/published.db")
if db_path.exists():
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute("SELECT wp_post_id, title, category, published_at FROM published_articles WHERE wp_post_id IN (5488, 5456, 5435)").fetchall()
    for r in rows:
        print(f"ID: {r[0]} | Title: {r[1]} | Cat: {r[2]} | Date: {r[3]}")
    conn.close()
