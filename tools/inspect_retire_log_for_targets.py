import json
from pathlib import Path

retire_file = Path("data/retire_log.jsonl")
targets = ["ather", "hexaware", "hyundai", "hdb", "tata capital"]

if retire_file.exists():
    with open(retire_file, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            entry = json.loads(line)
            title = entry.get("title", "").lower()
            slug = entry.get("slug", "").lower()
            target_slug = entry.get("target_slug", "").lower()
            for t in targets:
                if t in title or t in slug or t in target_slug:
                    print(f"[{t}] Post #{entry.get('post_id')} ({entry.get('date')}): {entry.get('title')} -> status:{entry.get('status')} redirect:{entry.get('redirect_to')}")
