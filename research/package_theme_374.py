import os
import zipfile
from pathlib import Path

build_dir = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\theme_build_370\ipo-bulletin")

out_zips = [
    Path(r"C:\Users\Raj K Verma\Desktop\ipo-bulletin-3.7.4.zip"),
    Path(r"C:\Users\Raj K Verma\Desktop\ipo-bulletin-3.7.3.zip"),
    Path(r"C:\Users\Raj K Verma\Desktop\Top_5_Latest_Themes_Backup\ipo-bulletin 3.7.4.zip"),
    Path(r"C:\Users\Raj K Verma\Desktop\Top_5_Latest_Themes_Backup\ipo-bulletin 3.7.3.zip"),
    Path(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.4.zip"),
    Path(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip"),
]

for out_zip in out_zips:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(build_dir):
            for file in files:
                file_path = Path(root) / file
                arc_name = file_path.relative_to(build_dir.parent)
                zf.write(file_path, arc_name)
    print(f"Created ZIP: {out_zip} ({out_zip.stat().st_size} bytes)")

print("Successfully packaged theme v3.7.4 with syntax fixes & dynamic market quote fetcher!")
