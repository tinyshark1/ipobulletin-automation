import json
from collections import Counter
from pathlib import Path

log_file = Path("data/entity_backfill_log.jsonl")
lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]

print(f"Total entries in backfill log: {len(lines)}")

assigned_taxonomies = Counter()
assigned_terms = Counter()
posts_with_ipo = []

for entry in lines:
    assigned = entry.get("assigned", {})
    post_id = entry.get("post_id")
    for tax, term_ids in assigned.items():
        assigned_taxonomies[tax] += len(term_ids)
        for tid in term_ids:
            assigned_terms[(tax, tid)] += 1
            if tax == "ipos":
                posts_with_ipo.append((post_id, tid))

print("\nAssigned taxonomy breakdown:")
for tax, count in assigned_taxonomies.items():
    print(f"  {tax}: {count} terms assigned across all posts")

print(f"\nUnique (taxonomy, term_id) pairs: {len(assigned_terms)}")
print(f"Total post-to-IPO assignments: {len(posts_with_ipo)}")

# Top 20 assigned IPO term IDs
print("\nTop 20 assigned terms:")
for (tax, tid), count in assigned_terms.most_common(20):
    print(f"  {tax} #{tid}: {count} posts")

# Check specifically for Ather, Hexaware, Hyundai, HDB (Term IDs 184, 204, 153, 203)
target_ids = [184, 204, 153, 203]
print("\nTarget hub term IDs check:")
for tid in target_ids:
    print(f"  ipos #{tid}: {assigned_terms.get(('ipos', tid), 0)} posts in backfill log")
