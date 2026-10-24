import sqlite3

con = sqlite3.connect('scratch/wordpress/wp-content/database/.ht.a687ad1136f7c35ea74c2d07c3998643/.ht.sqlite')
cur = con.cursor()
cur.execute("SELECT t.term_id, t.name, t.slug, tt.count FROM wp_terms t JOIN wp_term_taxonomy tt ON t.term_id = tt.term_id WHERE tt.taxonomy = 'ipob_ipo'")
rows = cur.fetchall()
print(f"Local SQLite ipob_ipo terms count: {len(rows)}")
for r in rows:
    print(f"  ID: {r[0]} | Name: {r[1]} | Slug: {r[2]} | Count: {r[3]}")
