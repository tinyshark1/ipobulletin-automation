import json
from pathlib import Path

cache = json.loads(Path("tools/live_200_posts_cache.json").read_text(encoding="utf-8"))
for p in cache:
    if p["id"] in [5578, 4920, 4518]:
        pid = p["id"]
        title = p["title"]
        content = p["content_rendered"]
        print(f"ID {pid}: {title}")
        print(f"Length of REST content_rendered: {len(content)}")
        # Check if content has inline style or byline card
        has_byline = "ipob-editorial-byline-card" in content
        has_style = "<style" in content
        print(f"Has byline card: {has_byline}, Has style block: {has_style}")
        # Check snippet
        print("First 300 chars:", content[:300])
        print("Last 300 chars:", content[-300:])
        print("-" * 60)
