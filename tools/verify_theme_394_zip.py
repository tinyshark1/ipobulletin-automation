import zipfile
from pathlib import Path

zip_path = Path("wp-plugin/dist/ipobulletin-v3.9.4.zip")
assert zip_path.exists(), "v3.9.4.zip does not exist"

with zipfile.ZipFile(zip_path, "r") as z:
    for name in z.namelist():
        if name.endswith("class-ipo-data.php"):
            content = z.read(name).decode("utf-8", errors="replace")
            for bad in ["krupashree", "awesome-et", "ipoalerts.in"]:
                assert bad not in content, f"Found {bad} in {name}!"
            assert "api.ipobulletin.com" in content, "api.ipobulletin.com not found!"
            assert "is_already_listed" in content, "is_already_listed not found!"
            assert "-60 days" in content, "-60 days filter not found!"
            print(f"VERIFIED {name}: Clean, official sources, 60-day filter, listed blacklist present!")

        if name.endswith("style.css"):
            content = z.read(name).decode("utf-8", errors="replace")
            assert "Version: 3.9.4" in content, "Version: 3.9.4 not found in style.css!"
            print(f"VERIFIED {name}: Version 3.9.4 confirmed!")

print("All v3.9.4 zip checks passed!")
