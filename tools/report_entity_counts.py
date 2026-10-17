import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "data" / "entity_backfill_report.csv"

def main():
    if not CSV_FILE.exists():
        print(f"File not found: {CSV_FILE}")
        return

    ipo_counts = Counter()
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ipo = row.get("ipo", "").strip()
            if ipo:
                ipo_counts[ipo] += 1

    targets = [
        "hexaware-technologies-ipo",
        "hyundai-motor-ipo",
        "hdb-financial-services-ipo",
        "afcons-infrastructure-ipo",
        "acme-solar-holdings-ipo",
        "acme-universal-ipo",
        "ather-energy-ipo",
        "shah-investor-s-home-ipo",
        "assetgro-fintech-ipo",
    ]

    print("=== Target Entity Hub Post Counts (Before vs Proposed After Backfill) ===")
    for t in targets:
        c = ipo_counts.get(t, 0)
        status = ">= 2 posts (INDEXABLE HUB)" if c >= 2 else "< 2 posts (noindex guard)"
        print(f"- {t}: 0 -> {c} posts [{status}]")

    print("\n=== Summary of All IPO Hubs ===")
    print(f"Total IPO Hubs with tagged posts: {len(ipo_counts)}")
    hubs_ge_2 = sum(1 for c in ipo_counts.values() if c >= 2)
    hubs_lt_2 = sum(1 for c in ipo_counts.values() if c < 2)
    print(f"Hubs with >= 2 posts (Qualify for Indexing): {hubs_ge_2}")
    print(f"Hubs with < 2 posts (Protected by noindex): {hubs_lt_2}")

if __name__ == "__main__":
    main()
