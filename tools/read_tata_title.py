import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
db_dir = ROOT / "scratch" / "wordpress" / "wp-content" / "database"
db_files = [f for f in db_dir.glob(".ht.*") if not f.name.endswith(".sqlite") and not f.name.endswith(".lock")]
db_path = db_files[0] if db_files else db_dir / ".ht.sqlite"

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cursor.fetchall()]
print("Tables:", tables)
for t in tables:
    if "posts" in t:
        print(f"Found posts table: {t}")
        cursor.execute(f"SELECT ID, post_title, post_name FROM {t} WHERE post_type='post'")
        for row in cursor.fetchall():
            print(f"  ID: {row[0]} | Title: {row[1]} | Slug: {row[2]}")
conn.close()
