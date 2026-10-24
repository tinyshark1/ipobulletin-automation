from pathlib import Path
import re

regex = re.compile(r"review_article")
for py in Path(".").rglob("*.py"):
    if "venv" in str(py) or ".git" in str(py):
        continue
    try:
        lines = py.read_text(encoding="utf-8").splitlines()
        for idx, line in enumerate(lines, 1):
            if regex.search(line):
                print(f"{py}:{idx}: {line.strip()[:100]}")
    except Exception:
        pass
