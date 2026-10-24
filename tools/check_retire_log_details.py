import json
from pathlib import Path

p = Path("data/retire_log.jsonl")
if p.exists():
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        data = json.loads(line)
        title = data.get("title", "").lower()
        if "ather" in title:
            print("RETIRED ATHER:", data)
        if "tata capital" in title:
            print("RETIRED TATA CAPITAL:", data)
