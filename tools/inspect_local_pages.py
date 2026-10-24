import sqlite3
from pathlib import Path

db_path = Path("scratch/wordpress/wp-content/database/.ht.a687ad1136f7c35ea74c2d07c3998643/.ht.sqlite")
conn = sqlite3.connect(db_path)
cur = conn.cursor()
for slug in ['contact-us', 'about-us', 'corrections-policy']:
    cur.execute("SELECT ID, post_name, post_title, post_content FROM wp_posts WHERE post_name=?", (slug,))
    row = cur.fetchone()
    if row:
        print(f"=== {row[1]} (ID {row[0]}) ===")
        print("Content sample (first 200 chars):", repr(row[3][:200]))
        print("Contains [ipob_contact_form]:", "[ipob_contact_form]" in row[3])
    else:
        print(f"=== {slug} NOT FOUND ===")
