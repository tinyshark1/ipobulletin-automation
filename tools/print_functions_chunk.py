import zipfile

with zipfile.ZipFile(r"C:\Users\Raj K Verma\Desktop\AI Projects\claude\19 09 2026\ipo-bulletin 3.7.3.zip", 'r') as z:
    content = z.read("ipo-bulletin/functions.php").decode('utf-8')
    for i, line in enumerate(content.splitlines()[215:265], start=216):
        print(f"{i}: {line}")
