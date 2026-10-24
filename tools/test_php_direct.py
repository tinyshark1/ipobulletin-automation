import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

res = subprocess.run([str(PHP_EXE), "-d", "display_errors=1", "-d", "error_reporting=E_ALL", "index.php"], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout[:500])
print("STDERR:", res.stderr)
