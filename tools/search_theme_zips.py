import os
import zipfile

zips = [
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip",
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.4.zip",
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 4.0.1.zip",
    r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\Claude outputs\ipo-bulletin-3.7.3-fixed.zip",
]

for zp in zips:
    if os.path.exists(zp):
        with zipfile.ZipFile(zp, 'r') as z:
            names = [n for n in z.namelist() if "upcoming" in n or "watch-empty" in n or n.endswith(".php")]
            print(f"=== {os.path.basename(zp)} ===")
            for n in names:
                if "upcoming" in n or "page" in n:
                    print("  ", n)
                    # Check content
                    content = z.read(n).decode('utf-8', errors='ignore')
                    if "watch-empty" in content or "filter-bar" in content:
                        print(f"    FOUND in {n}!")
