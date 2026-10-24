import os
from pathlib import Path

user_home = Path(r"C:\Users\Raj K Verma")
for root, dirs, files in os.walk(user_home):
    # skip some huge cache dirs
    if any(p in root for p in ["AppData", "node_modules", ".git", "venv", ".vscode"]):
        continue
    for f in files:
        if "3.9" in f or "ipobulletin-v3" in f:
            print(os.path.join(root, f))
