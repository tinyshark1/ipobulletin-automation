import sqlite3
from pathlib import Path

db_path = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\scratch\wordpress\wp-content\database\.ht.a687ad1136f7c35ea74c2d07c3998643\.ht.sqlite")
conn = sqlite3.connect(db_path)
c = conn.cursor()
c.execute("SELECT COUNT(*) FROM wp_posts WHERE post_type='post' AND post_status='publish'")
print("Publish posts count:", c.fetchone()[0])
c.execute("SELECT COUNT(*) FROM wp_posts")
print("Total rows in wp_posts:", c.fetchone()[0])

c.execute("SELECT ID, post_title, length(post_content) FROM wp_posts WHERE post_type='post' LIMIT 10")
for row in c.fetchall():
    print(row)
