import csv
import sqlite3
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "published.db"
CSV_FILE = ROOT / "data" / "entity_backfill_report.csv"

TARGETS = ["hexaware", "hyundai", "hdb", "afcons", "acme", "ather", "assetgro", "shah", "tata"]

print("=== Scanning published.db for target entities ===")
con = sqlite3.connect(DB_FILE)
con.row_factory = sqlite3.Row
cur = con.cursor()
for t in TARGETS:
    cur.execute(f"SELECT wp_post_id, title, source_url FROM published_articles WHERE title LIKE '%{t}%' OR source_url LIKE '%{t}%'")
    rows = cur.fetchall()
    print(f"\nTarget '{t}': {len(rows)} posts found in published.db")
    for r in rows[:5]:
        print(f"  #{r['wp_post_id']}: {r['title']} ({r['source_url']})")

print("\n=== Scanning entity_backfill_report.csv for target entities ===")
if CSV_FILE.exists():
    with CSV_FILE.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        matched = {t: [] for t in TARGETS}
        for row in reader:
            for t in TARGETS:
                if t in row["title"].lower() or t in row["ipo"].lower():
                    matched[t].append(row)
        for t, rows in matched.items():
            print(f"Target '{t}': {len(rows)} posts matched in backfill report")
            for r in rows[:3]:
                print(f"  #{r['post_id']} -> IPO Hub: '{r['ipo']}' (Title: {r['title'][:60]}...)")
