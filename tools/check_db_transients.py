import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "scratch" / "wordpress" / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"

conn = sqlite3.connect(str(DB_FILE))
cursor = conn.cursor()
cursor.execute("SELECT option_name FROM wp_options WHERE option_name LIKE '%transient%'")
for r in cursor.fetchall():
    print(r[0])
conn.close()
