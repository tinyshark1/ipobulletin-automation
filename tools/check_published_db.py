import sqlite3

con = sqlite3.connect('data/published.db')
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cur.fetchall()
print("Tables:", tables)
for t in tables:
    tname = t[0]
    print(f"\n--- {tname} ---")
    cur.execute(f"PRAGMA table_info({tname})")
    cols = [c[1] for c in cur.fetchall()]
    print("Columns:", cols)
    cur.execute(f"SELECT * FROM {tname} ORDER BY rowid DESC LIMIT 5")
    for r in cur.fetchall():
        print(r)
