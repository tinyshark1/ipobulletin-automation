import os
from pathlib import Path

search_paths = [
    Path(r"C:\Users\Raj K Verma\Desktop"),
    Path(r"C:\Users\Raj K Verma\Downloads"),
    Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch"),
]

for base in search_paths:
    if not base.exists():
        continue
    for root, dirs, files in os.walk(base):
        for f in files:
            if "3.9" in f or "ipobulletin" in f.lower() or "ipo-bulletin" in f.lower():
                if f.endswith(".zip") or f.endswith(".php"):
                    full_p = os.path.join(root, f)
                    if "site-packages" not in full_p and ".git" not in full_p:
                        print(f"{f} -> {full_p}")
