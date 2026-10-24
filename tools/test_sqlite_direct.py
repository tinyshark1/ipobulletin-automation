import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

define('ABSPATH', __DIR__ . '/');
define('WPINC', 'wp-includes');
define('WP_CONTENT_DIR', __DIR__ . '/wp-content');
define('DB_DIR', __DIR__ . '/wp-content/database/');
define('DB_FILE', '.ht.sqlite');

require_once __DIR__ . '/wp-includes/class-wpdb.php';
require_once __DIR__ . '/wp-content/db.php';

global $wpdb;
echo "wpdb is set: " . (isset($wpdb) ? 'YES' : 'NO') . "\\n";
if (isset($wpdb)) {
    echo "wpdb class: " . get_class($wpdb) . "\\n";
    echo "wpdb error: " . $wpdb->error . "\\n";
}
"""

test_file = WP_DIR / "test_wpdb_init.php"
test_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
