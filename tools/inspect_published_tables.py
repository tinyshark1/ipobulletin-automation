import sqlite3
from pathlib import Path

db_path = Path("data/published.db")
if db_path.exists():
    conn = sqlite3.connect(db_path)
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    print("Tables:", tables)
    for t in tables:
        tname = t[0]
        count = conn.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
        cols = [c[1] for c in conn.execute(f"PRAGMA table_info({tname})").fetchall()]
        print(f"Table {tname} has {count} rows. Columns: {cols}")
