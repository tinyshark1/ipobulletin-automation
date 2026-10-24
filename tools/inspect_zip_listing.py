import zipfile
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP_PATH = ROOT / "wp-plugin" / "dist" / "ipobulletin-v4.zip"

print(f"Archive:  {ZIP_PATH.name}")
print("  Length      Date    Time    Name")
print("---------  ---------- -----   ----")

total_size = 0
total_files = 0
with zipfile.ZipFile(ZIP_PATH, 'r') as zf:
    for info in zf.infolist():
        dt = datetime.datetime(*info.date_time)
        dt_str = dt.strftime("%Y-%m-%d %H:%M")
        print(f"{info.file_size:9d}  {dt_str}   {info.filename}")
        total_size += info.file_size
        total_files += 1

print("---------                     -------")
print(f"{total_size:9d}                     {total_files} files")
