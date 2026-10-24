import os
import zipfile

kw_list = ["bloginfo('description')", "bloginfo( 'description' )", "description", "wp_head"]

# Search in theme zips
for zp in [
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip",
    r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 4.0.1.zip",
]:
    if os.path.exists(zp):
        with zipfile.ZipFile(zp, 'r') as z:
            for n in z.namelist():
                if n.endswith(".php"):
                    content = z.read(n).decode('utf-8', errors='ignore')
                    if "name=\"description\"" in content or "name='description'" in content:
                        print(f"Found meta description in {zp} -> {n}")

# Search in wp-plugin
for root, dirs, files in os.walk("wp-plugin"):
    for f in files:
        if f.endswith(".php"):
            fp = os.path.join(root, f)
            content = open(fp, 'r', encoding='utf-8', errors='ignore').read()
            if "name=\"description\"" in content or "name='description'" in content or "name=\\\"description\\\"" in content:
                print(f"Found meta description in wp-plugin -> {fp}")
