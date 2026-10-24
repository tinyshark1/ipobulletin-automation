import zipfile

with zipfile.ZipFile(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip", 'r') as z:
    for n in z.namelist():
        if n.endswith(".php"):
            content = z.read(n).decode('utf-8', errors='ignore')
            if "ipob_render_ipo_tabs_section" in content or "class IPOB_Data" in content:
                print(f"Found in {n}!")
