import csv
from pathlib import Path

csv_path = Path("data/full_post_audit_1394.csv")
with csv_path.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print(f"Total posts in full_post_audit_1394.csv: {len(rows)}")

targets = ["ather", "hexaware", "hyundai", "hdb", "tata capital", "swiggy", "bajaj"]

for t in targets:
    matches = [r for r in rows if t in r["title"].lower() or t in r["url"].lower()]
    print(f"\nTarget '{t}': {len(matches)} matching posts in audit CSV")
    for m in matches[:5]:
        print(f"  #{m['post_id']} ({m['date']}): {m['title']}")
        print(f"    URL: {m['url']}")
