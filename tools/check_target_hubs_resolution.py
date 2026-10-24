import csv
from pathlib import Path

report = Path("data/entity_backfill_report.csv")
with report.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

targets = ["ather", "hexaware", "hyundai", "hdb"]

for target in targets:
    matching = [r for r in rows if target in r["title"].lower()]
    print(f"\n================ Target: '{target}' (Found {len(matching)} posts) ================")
    for m in matching:
        print(f"Post #{m['post_id']} ({m['date'][:10]}): {m['title'][:60]}")
        print(f"  Proposed -> IPO: '{m.get('ipo')}' (Name: '{m.get('ipo_name')}') | Stock: '{m.get('stock')}' | Indices: '{m.get('indices')}'")
        print(f"  Confidence: {m.get('confidence')} | Review: {m.get('review')}")
