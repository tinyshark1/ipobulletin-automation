import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for p in ROOT.rglob("*.py"):
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        if "author" in text and "about-us" in text:
            print(f"Match in python file: {p.relative_to(ROOT)}")
            for line in text.splitlines():
                if "author" in line and "about-us" in line:
                    print(f"  {line.strip()[:100]}")
    except Exception:
        pass

for p in ROOT.rglob("*.php"):
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        if "author" in text and "about-us" in text:
            print(f"Match in PHP file: {p.relative_to(ROOT)}")
            for line in text.splitlines():
                if "author" in line and "about-us" in line:
                    print(f"  {line.strip()[:100]}")
    except Exception:
        pass

for p in (ROOT / "h-a-exchange").rglob("*.md"):
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        if "author" in text and "about-us" in text:
            print(f"Match in exchange MD: {p.relative_to(ROOT)}")
            for line in text.splitlines():
                if "author" in line and "about-us" in line:
                    print(f"  {line.strip()[:100]}")
    except Exception:
        pass
