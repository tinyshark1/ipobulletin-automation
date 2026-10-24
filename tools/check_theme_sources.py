import zipfile
from pathlib import Path

zip_path = Path("h-a-exchange/antigravity-notes/for-review/ipobulletin-v3.9.3.zip")
if zip_path.exists():
    with zipfile.ZipFile(zip_path, "r") as zf:
        matches = [f for f in zf.namelist() if "class-ipo-data.php" in f]
        print("Found in v3.9.3.zip:", matches)
        if matches:
            content = zf.read(matches[0]).decode("utf-8", errors="replace")
            for line in content.splitlines():
                if any(bad in line for bad in ["krupashree", "awesome-et", "ipoalerts.in"]):
                    print("BAD SOURCE IN v3.9.3:", line.strip())
else:
    print("v3.9.3.zip does not exist!")
