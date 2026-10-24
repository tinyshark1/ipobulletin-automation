import sqlite3

conn = sqlite3.connect('data/published.db')
cur = conn.cursor()
cur.execute("SELECT id, title, published_at FROM posts WHERE title LIKE '%Ather%' ORDER BY published_at DESC LIMIT 5")
rows = cur.fetchall()
print("Ather posts:")
for r in rows:
    print(r)
