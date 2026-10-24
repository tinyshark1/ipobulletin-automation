import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

// Hook wp_die to print reason
add_action('wp_die_handler', function() {
    return function($message, $title, $args) {
        echo "\\n[WP_DIE CALLED]\\n";
        echo "Title: $title\\n";
        echo "Message: $message\\n";
        if (isset($GLOBALS['wpdb'])) {
            echo "wpdb error: " . $GLOBALS['wpdb']->last_error . "\\n";
        }
        exit(1);
    };
});

require_once __DIR__ . '/wp-load.php';
"""

diag_file = WP_DIR / "test_wp_die.php"
diag_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(diag_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
