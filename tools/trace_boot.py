import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
echo "Step 1: start\\n";
$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['SERVER_NAME'] = '127.0.0.1';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REQUEST_METHOD'] = 'GET';
echo "Step 2: before wp-config\\n";
require_once __DIR__ . '/wp-config.php';
echo "Step 3: after wp-config\\n";
"""

test_file = WP_DIR / "trace_boot.php"
test_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
