import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

function my_custom_die_handler($message, $title = '', $args = array()) {
    echo "\\n[WP_DIE CALLED]\\n";
    echo "Title: $title\\n";
    echo "Message: " . (is_wp_error($message) ? $message->get_error_message() : $message) . "\\n";
    if (isset($GLOBALS['wpdb'])) {
        echo "wpdb class: " . get_class($GLOBALS['wpdb']) . "\\n";
        echo "wpdb error: " . $GLOBALS['wpdb']->last_error . "\\n";
        echo "wpdb dbhost: " . $GLOBALS['wpdb']->dbhost . "\\n";
    }
    exit(1);
}

define('WP_DIE_HANDLER', 'my_custom_die_handler');
require_once __DIR__ . '/wp-load.php';
"""

diag_file = WP_DIR / "test_wp_die2.php"
diag_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(diag_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
