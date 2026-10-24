from pathlib import Path
import re

patterns = [r"analytics", r"search_console", r"gsc", r"traffic", r"queries", r"views"]
regex = re.compile("|".join(patterns), re.IGNORECASE)

for p in Path(".").rglob("*"):
    if "venv" in str(p) or ".git" in str(p):
        continue
    if p.is_file() and (regex.search(p.name) or p.suffix in (".csv", ".json", ".md")):
        try:
            if regex.search(str(p)):
                print(f"File: {p}")
        except Exception:
            pass
