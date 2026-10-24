import zipfile
import sys

sys.stdout.reconfigure(encoding='utf-8')

with zipfile.ZipFile(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip", 'r') as z:
    content = z.read("ipo-bulletin/inc/class-ipo-data.php").decode('utf-8')
    print("=== class-ipo-data.php (lines 100-250) ===")
    for i, line in enumerate(content.splitlines()[100:250], start=101):
        print(f"{i}: {line}")
