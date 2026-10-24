import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    log_file = Path("data/retire_log.jsonl")
    if not log_file.exists():
        print("data/retire_log.jsonl not found")
        return

    all_items = []
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entry = json.loads(line)
                if entry.get("execute"):
                    all_items.extend(entry.get("items", []))

    print(f"Total executed retired items: {len(all_items)}")
    
    # Analyze redirect targets
    targets = {}
    generic_ipo = []
    for it in all_items:
        target = it.get("to", "")
        targets[target] = targets.get(target, 0) + 1
        if target == "/ipo/":
            generic_ipo.append(it)

    print("\nTarget breakdown:")
    for tgt, count in sorted(targets.items(), key=lambda x: -x[1]):
        print(f"  {tgt}: {count}")

    print(f"\nItems redirected to generic /ipo/ ({len(generic_ipo)}):")
    for it in generic_ipo:
        print(f"  ID {it.get('id')}: {it.get('path')} -> {it.get('to')}")

if __name__ == "__main__":
    main()
