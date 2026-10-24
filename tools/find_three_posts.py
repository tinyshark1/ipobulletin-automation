import sqlite3
import glob

terms = ['Nifty IT', 'Sathya', 'Anchor']
for db in glob.glob('data/*.db') + glob.glob('*.db'):
    try:
        conn = sqlite3.connect(db)
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for t in tables:
            for term in terms:
                try:
                    cols = [c[1] for c in cur.execute(f"PRAGMA table_info({t})").fetchall()]
                    title_col = 'title' if 'title' in cols else (cols[1] if len(cols) > 1 else cols[0])
                    rows = cur.execute(f"SELECT * FROM {t} WHERE {title_col} LIKE ? LIMIT 5", (f"%{term}%",)).fetchall()
                    if rows:
                        print(f"Found '{term}' in {db} ({t}):")
                        for r in rows:
                            print(f"   {r}")
                except Exception as e:
                    pass
    except Exception as e:
        pass
