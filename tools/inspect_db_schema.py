import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "published.db"

con = sqlite3.connect(DB_FILE)
cur = con.cursor()
tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print("Tables:", tables)

for t in tables:
    t_name = t[0]
    print(f"\n--- Table: {t_name} ---")
    cur.execute(f"PRAGMA table_info({t_name})")
    cols = cur.fetchall()
    for c in cols:
        print(f"  {c[1]} ({c[2]})")
    count = cur.execute(f"SELECT COUNT(*) FROM {t_name}").fetchone()[0]
    print(f"Total rows: {count}")
