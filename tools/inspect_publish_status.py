import sqlite3
import json
from pathlib import Path
import datetime as dt

def main():
    today = dt.datetime.now().strftime("%Y-%m-%d")
    print(f"=== PUBLISHED DB FOR {today} ===")
    con = sqlite3.connect("data/published.db")
    cur = con.cursor()
    cur.execute("SELECT id, title, wp_post_id, published_at, status FROM published_articles WHERE published_at LIKE ? ORDER BY id ASC", (f"{today}%",))
    rows = cur.fetchall()
    print(f"Total published rows today: {len(rows)}")
    for r in rows:
        print(f"  #{r[2]} ({r[0]}): {r[1]} at {r[3]}")
    con.close()

    # Check publish_history.json / bot_state.json if any
    for fname in ["data/bot_state.json", "data/publish_history.json", "data/publish_log.jsonl"]:
        p = Path(fname)
        if p.exists():
            print(f"\n=== {fname} ===")
            if fname.endswith(".jsonl"):
                lines = p.read_text(encoding="utf-8").strip().splitlines()[-10:]
                for l in lines:
                    print(l[:120])
            else:
                print(p.read_text(encoding="utf-8")[:500])

if __name__ == "__main__":
    main()
