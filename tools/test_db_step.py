import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

define('ABSPATH', __DIR__ . '/');
define('WP_CONTENT_DIR', __DIR__ . '/wp-content');
require_once __DIR__ . '/wp-includes/load.php';
require_once __DIR__ . '/wp-config.php';

echo "Testing db.php inclusion:\\n";
$db_file = WP_CONTENT_DIR . '/db.php';
echo "db.php exists: " . (file_exists($db_file) ? 'yes' : 'no') . "\\n";

require_once $db_file;
echo "DB Engine after db.php: " . (defined('DB_ENGINE') ? DB_ENGINE : 'not defined') . "\\n";
"""

diag_file = WP_DIR / "test_db_step.php"
diag_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(diag_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
