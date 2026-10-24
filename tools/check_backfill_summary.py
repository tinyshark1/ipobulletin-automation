import csv
import json
from pathlib import Path

report = Path("data/entity_backfill_report.csv")
with report.open(encoding="utf-8") as f:
    reader = list(csv.DictReader(f))

tagged = [r for r in reader if r.get("ipo") or r.get("stock") or r.get("indices")]
print(f"Total posts in report: {len(reader)}")
print(f"Total posts planned for tagging: {len(tagged)}")

log_file = Path("data/entity_backfill_log.jsonl")
if log_file.exists():
    log_lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    ok_count = sum(1 for entry in log_lines if entry.get("ok"))
    failed_count = sum(1 for entry in log_lines if not entry.get("ok"))
    print(f"Executed log entries: {len(log_lines)} (Success: {ok_count}, Failed: {failed_count})")
    print(f"Remaining to tag: {len(tagged) - ok_count}")
