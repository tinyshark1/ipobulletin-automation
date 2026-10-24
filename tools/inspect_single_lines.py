import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
test_file = WP_DIR / "test_single.php"

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, cwd=str(WP_DIR))
html = res.stdout.decode("utf-8", errors="replace")

# Print out lines around article-container
lines = html.splitlines()
for idx, line in enumerate(lines):
    if "article-container" in line:
        print("\n--- Found article-container at line", idx, "---")
        for j in range(max(0, idx-5), min(idx+35, len(lines))):
            print(f"{j}: {lines[j]}")
