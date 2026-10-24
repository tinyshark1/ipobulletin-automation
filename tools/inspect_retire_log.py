from pathlib import Path
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

log_file = Path("data/retire_log.jsonl")
if log_file.exists():
    with open(log_file, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, 1):
            line = line.strip()
            if line:
                d = json.loads(line)
                print(f"#{idx}: {d}")
