import hashlib
import os
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(".").resolve()
SRC = ROOT / "wp-theme" / "ipobulletin-v4-409"
OUT_ZIP = ROOT / "FINAL_UPLOAD" / "04_ipobulletin-v4-409-4.1.20.zip"
SUMS_FILE = ROOT / "FINAL_UPLOAD" / "SHA256SUMS.txt"

# 1. Lint all php in wp-theme/
for p in sorted((ROOT / "wp-theme").rglob("*.php")):
    r = subprocess.run(["php", "-l", str(p)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"LINT FAILED on {p}:\n{r.stderr or r.stdout}")
print("PHP syntax lint clean across all theme files.")

# 2. Build Zip with inner folder name ipobulletin-v4-409
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(SRC):
        for file in sorted(files):
            full_path = Path(root) / file
            rel = full_path.relative_to(SRC.parent)  # will start with ipobulletin-v4-409/
            z.write(full_path, rel.as_posix())

sha = hashlib.sha256(OUT_ZIP.read_bytes()).hexdigest()
size = OUT_ZIP.stat().st_size
print(f"Created {OUT_ZIP.name}: {size:,} bytes, SHA256: {sha}")

# 3. Update SHA256SUMS.txt
lines = []
if SUMS_FILE.exists():
    for line in SUMS_FILE.read_text(encoding="utf-8").splitlines():
        if "04_ipobulletin" not in line and line.strip():
            lines.append(line.strip())

lines.append(f"{sha}  04_ipobulletin-v4-409-4.1.20.zip")
SUMS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Updated {SUMS_FILE.name}:")
print(SUMS_FILE.read_text(encoding="utf-8"))
