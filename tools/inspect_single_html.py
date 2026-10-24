import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['REQUEST_URI'] = '/hyundai-motor-india-ipo-analysis/';
$_SERVER['REQUEST_METHOD'] = 'GET';
require_once __DIR__ . '/index.php';
"""

test_file = WP_DIR / "test_single.php"
test_file.write_text(TEST_PHP, encoding="utf-8")
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, cwd=str(WP_DIR))
stdout_str = res.stdout.decode("utf-8", errors="replace")
print("Output length:", len(stdout_str))
print("First 500 chars:\n", stdout_str[:500])
print("\nIs article-title in output?", "article-title" in stdout_str)
if "article-title" in stdout_str:
    for line in stdout_str.splitlines():
        if "article-title" in line or "ipob-audio" in line or "AI-narrated" in line or "404" in line:
            print("Line:", line.strip())
