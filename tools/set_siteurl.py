import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "scratch" / "wordpress" / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"

conn = sqlite3.connect(str(DB_FILE))
cursor = conn.cursor()

cursor.execute("UPDATE wp_options SET option_value = 'http://127.0.0.1:8888' WHERE option_name = 'siteurl'")
cursor.execute("UPDATE wp_options SET option_value = 'http://127.0.0.1:8888' WHERE option_name = 'home'")
conn.commit()

cursor.execute("SELECT option_name, option_value FROM wp_options WHERE option_name IN ('siteurl', 'home', 'template', 'stylesheet')")
for row in cursor.fetchall():
    print(f"{row[0]}: {row[1]}")

conn.close()
print("[OK] Updated siteurl and home to http://127.0.0.1:8888")
