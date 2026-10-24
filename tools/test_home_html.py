import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REQUEST_METHOD'] = 'GET';
require_once __DIR__ . '/index.php';
"""

test_file = WP_DIR / "test_home.php"
test_file.write_text(TEST_PHP, encoding="utf-8")

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, cwd=str(WP_DIR))
stdout_str = res.stdout.decode("utf-8", errors="replace")
print("Output length:", len(stdout_str))
print("First 300 chars:\n", stdout_str[:300])

lines = stdout_str.splitlines()
print(f"Total lines: {len(lines)}")
for idx in range(min(50, len(lines))):
    if any(k in lines[idx] for k in ["body", "header", "ticker", "container", "hero"]):
        print(f"{idx}: {lines[idx]}")
