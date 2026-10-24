import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

code = """<?php
$p = realpath(__DIR__ . '/wp-content/plugins/sqlite-database-integration');
echo "Plugin path: " . ($p ? $p : 'FALSE') . "\\n";
$target = $p . '/wp-includes/sqlite/db.php';
echo "Target path: $target\\n";
echo "Exists: " . (file_exists($target) ? 'YES' : 'NO') . "\\n";
"""

tfile = WP_DIR / "check_paths.php"
tfile.write_text(code, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(tfile)], capture_output=True, text=True, cwd=str(WP_DIR))
print(res.stdout)
