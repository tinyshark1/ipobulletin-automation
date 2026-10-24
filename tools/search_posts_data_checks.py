import sqlite3
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def main():
    con = sqlite3.connect("data/published.db")
    cur = con.cursor()
    patterns = ["%DEE%", "%Zetwerk%", "%ITC%"]
    for p in patterns:
        cur.execute("SELECT id, wp_post_id, title, published_at FROM published_articles WHERE title LIKE ? ORDER BY id DESC", (p,))
        rows = cur.fetchall()
        print(f"=== Pattern {p} ({len(rows)} matches) ===")
        for r in rows:
            print(f"  #{r[1]} (id {r[0]}): {r[2]} [{r[3]}]")
    con.close()

if __name__ == "__main__":
    main()
