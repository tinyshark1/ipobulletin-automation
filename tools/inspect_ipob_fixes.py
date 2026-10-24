import zipfile
from pathlib import Path

zip_path = Path("C:/Users/Raj K Verma/Downloads/ipob-site-fixes-1.8.7.zip")
with zipfile.ZipFile(zip_path, 'r') as zf:
    content = zf.read("ipob-fixes/ipob-fixes.php").decode("utf-8", errors="replace")
    lines = content.splitlines()
    for idx, line in enumerate(lines, 1):
        if any(w in line for w in ["author", "about-us", "is_author", "template_redirect", "wp_redirect"]):
            print(f"{idx}: {line}")
