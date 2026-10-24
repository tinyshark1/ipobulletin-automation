import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT_CSV = ROOT / "data" / "full_post_audit_1394.csv"

with open(AUDIT_CSV, mode="r", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

no_ipo_market_analysis = [
    r for r in rows
    if r.get("category") == "Market Analysis" and r.get("has_ipo_angle") == "No"
]

print(f"Total Market Analysis posts with has_ipo_angle == 'No': {len(no_ipo_market_analysis)}")
print("First 5 posts:")
for p in no_ipo_market_analysis[:5]:
    print(f"  #{p['post_id']} - {p['title']} ({p['url']})")
