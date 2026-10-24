import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cache_file = ROOT / "data" / "all_wp_posts_cache.json"

posts = json.loads(cache_file.read_text(encoding="utf-8"))
tables_found = []
for p in posts[:100]:
    content = p.get("content", {}).get("rendered", "")
    t_matches = re.findall(r"(<table.*?</table>)", content, re.DOTALL)
    if t_matches:
        for t in t_matches:
            # show snippet
            clean_t = re.sub(r"\s+", " ", t[:200])
            tables_found.append(clean_t)

print(f"Found {len(tables_found)} tables in first 100 posts. Sample types:")
for t in set(tables_found[:10]):
    print("TABLE:", t)
