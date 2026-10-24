import urllib.request
import json
import sqlite3
from pathlib import Path

db_path = Path("scratch/wordpress/wp-content/database/.ht.a687ad1136f7c35ea74c2d07c3998643/.ht.sqlite")
conn = sqlite3.connect(db_path)
cur = conn.cursor()

PAGES = ["contact-us", "contact-us-2", "about-us", "corrections-policy"]

for slug in PAGES:
    url = f"https://ipobulletin.com/wp-json/wp/v2/pages?slug={slug}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
    except Exception as e:
        print(f"Error fetching live {slug}: {e}")
        continue

    if not data:
        print(f"No data returned for {slug}")
        continue

    p = data[0]
    live_id = p["id"]
    title = p["title"]["rendered"]
    content = p["content"]["rendered"]
    print(f"Live page {slug} (ID {live_id}, title '{title}', content len {len(content)})")
    print(f"Contains [ipob_contact_form]: {'[ipob_contact_form]' in content}")

    # Check if exists in local DB
    cur.execute("SELECT ID FROM wp_posts WHERE post_name=?", (slug,))
    existing = cur.fetchone()
    if existing:
        cur.execute(
            "UPDATE wp_posts SET post_title=?, post_content=?, post_status='publish' WHERE ID=?",
            (title, content, existing[0])
        )
        print(f"  -> Updated local page ID {existing[0]}")
    else:
        # Insert page
        cur.execute(
            """INSERT INTO wp_posts 
            (post_author, post_date, post_date_gmt, post_content, post_title, post_excerpt, to_ping, pinged, post_content_filtered, post_status, comment_status, ping_status, post_name, post_modified, post_modified_gmt, post_parent, post_type)
            VALUES (1, datetime('now'), datetime('now'), ?, ?, '', '', '', '', 'publish', 'closed', 'closed', ?, datetime('now'), datetime('now'), 0, 'page')""",
            (content, title, slug)
        )
        new_id = cur.lastrowid
        print(f"  -> Created local page ID {new_id}")

conn.commit()
print("Done syncing live pages to local DB!")
