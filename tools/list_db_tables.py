import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "scratch" / "wordpress" / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"

conn = sqlite3.connect(str(DB_FILE))
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cursor.fetchall()]
print(f"Tables in SQLite ({len(tables)}):", tables)
conn.close()
