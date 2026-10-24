import subprocess
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"

targets = [
    ROOT / "wp-theme" / "ipobulletin-v4",
    ROOT / "wp-plugin" / "ipob-hubs",
    ROOT / "wp-plugin" / "ipob-accounts"
]

total = 0
errors = []

for target in targets:
    for root, dirs, files in os.walk(target):
        for f in files:
            if f.endswith(".php"):
                total += 1
                p = os.path.join(root, f)
                res = subprocess.run([str(PHP_EXE), "-l", p], capture_output=True, text=True)
                if res.returncode != 0:
                    errors.append((p, res.stderr or res.stdout))

print(f"Linted {total} PHP files across theme & plugins.")
if errors:
    print(f"\n[FAIL] Found {len(errors)} syntax errors:")
    for p, err in errors:
        print(f"  {p}: {err.strip()}")
else:
    print("[SUCCESS] All PHP files passed syntax check with zero errors!")
