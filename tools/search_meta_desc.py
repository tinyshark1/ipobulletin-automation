import os
import zipfile

kw = "Live IPO GMP Today, Upcoming Mainboard"

# Search in wp-plugin
for root, dirs, files in os.walk("wp-plugin"):
    for f in files:
        fp = os.path.join(root, f)
        try:
            content = open(fp, 'r', encoding='utf-8', errors='ignore').read()
            if kw in content:
                print("Found in wp-plugin:", fp)
        except:
            pass

# Search in theme zips
for zp in [
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip",
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.4.zip",
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 4.0.1.zip",
]:
    if os.path.exists(zp):
        with zipfile.ZipFile(zp, 'r') as z:
            for n in z.namelist():
                content = z.read(n).decode('utf-8', errors='ignore')
                if kw in content:
                    print(f"Found in {zp} -> {n}")
