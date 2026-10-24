import zipfile
from pathlib import Path

zip_path = Path("C:/Users/Raj K Verma/Downloads/ipob-site-fixes-1.8.7.zip")
with zipfile.ZipFile(zip_path, 'r') as zf:
    content = zf.read("ipob-fixes/ipob-fixes.php").decode("utf-8", errors="replace")
    lines = content.splitlines()
    for idx in range(360, min(390, len(lines))):
        print(f"{idx+1}: {lines[idx]}")
