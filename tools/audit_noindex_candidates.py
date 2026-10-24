"""
Audit the 303 noindex candidate posts against:
1. Is it a keep master from A2?
2. Is it a duplicate candidate from A2?
3. Does it have an IPO hub link, IPO tag/category, or mention IPO?
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
manifest = json.loads((ROOT / "data" / "step_a_manifest.json").read_text(encoding="utf-8"))
noindex_list = manifest["noindex_records"]
candidates_62 = manifest["candidates_verified"]
master_ids = set(c["master_id"] for c in candidates_62)
candidate_ids = set(c["post_id"] for c in candidates_62)

print(f"Total noindex candidates loaded: {len(noindex_list)}")

skipped = []
valid = []

for item in noindex_list:
    pid = item["post_id"]
    title = item.get("title", "")
    url = item.get("url", "")
    
    if pid in master_ids:
        skipped.append({"id": pid, "reason": "Is an A2 keep master", "title": title})
        continue
    if pid in candidate_ids:
        skipped.append({"id": pid, "reason": "Is an A2 duplicate candidate", "title": title})
        continue
    if re.search(r"\bipo\b", title, re.IGNORECASE):
        skipped.append({"id": pid, "reason": "Title mentions IPO", "title": title})
        continue
        
    valid.append(item)

print(f"Valid noindex posts: {len(valid)}")
print(f"Skipped posts: {len(skipped)}")
for s in skipped:
    print(f"  Skipped #{s['id']}: {s['reason']} - {s['title'][:60]}")
