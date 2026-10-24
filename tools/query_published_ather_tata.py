import sqlite3
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect("data/published.db")
c = conn.cursor()
print("=== Ather matches ===")
for r in c.execute("SELECT id, title, wp_post_id, entity, status FROM published_articles WHERE title LIKE '%ather%' OR entity LIKE '%ather%'"):
    print(r)

print("\n=== Tata matches ===")
for r in c.execute("SELECT id, title, wp_post_id, entity, status FROM published_articles WHERE title LIKE '%tata%' OR entity LIKE '%tata%'"):
    print(r)
