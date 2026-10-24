import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESKTOP = Path("C:/Users/Raj K Verma/Desktop")
DOWNLOADS = Path("C:/Users/Raj K Verma/Downloads")

print("--- Searching for ipob-fixes, ipo-bulletin-core, or author redirect ---")

search_paths = [ROOT, DESKTOP, DOWNLOADS]

for base in search_paths:
    if not base.exists():
        continue
    for root, dirs, files in os.walk(base):
        for f in files:
            p = Path(root) / f
            lower = f.lower()
            if "fix" in lower or "core" in lower or "author" in lower or "seo" in lower or "aioseo" in lower:
                if lower.endswith((".php", ".txt", ".htaccess")):
                    try:
                        text = p.read_text(encoding="utf-8", errors="replace")
                        if "author" in text.lower() and ("about-us" in text.lower() or "is_author" in text.lower()):
                            print(f"[MATCH FILE] {p}")
                            for line in text.splitlines():
                                if "author" in line.lower() and ("about-us" in line.lower() or "redirect" in line.lower() or "is_author" in line.lower()):
                                    print(f"   {line.strip()[:120]}")
                    except Exception:
                        pass
                elif lower.endswith(".zip"):
                    try:
                        with zipfile.ZipFile(p, 'r') as zf:
                            for name in zf.namelist():
                                if name.endswith(".php"):
                                    try:
                                        content = zf.read(name).decode("utf-8", errors="replace")
                                        if "author" in content.lower() and ("about-us" in content.lower() or "is_author" in content.lower()):
                                            print(f"[MATCH ZIP] {p} -> {name}")
                                            for line in content.splitlines():
                                                if "author" in line.lower() and ("about-us" in line.lower() or "redirect" in line.lower() or "is_author" in line.lower()):
                                                    print(f"   {line.strip()[:120]}")
                                    except Exception:
                                        pass
                    except Exception:
                        pass
