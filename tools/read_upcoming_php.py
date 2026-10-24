import zipfile
import sys

sys.stdout.reconfigure(encoding='utf-8')

with zipfile.ZipFile(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip", 'r') as z:
    content = z.read("ipo-bulletin/page-upcoming-ipos.php").decode('utf-8')
    print("=== page-upcoming-ipos.php ===")
    print(content)
