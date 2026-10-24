import shutil
import time
from pathlib import Path

src = Path("wp-plugin/dist/ipobulletin-v4.zip").resolve()
dst = Path(r"C:\Users\Raj K Verma\Desktop\1010\ipobulletin-v4.zip")

for _ in range(5):
    try:
        shutil.copy2(src, dst)
        print(f"Updated {dst} ({dst.stat().st_size:,} bytes)")
        break
    except PermissionError:
        time.sleep(0.5)
