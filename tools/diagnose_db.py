import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

require_once __DIR__ . '/wp-load.php';
global $wpdb;
echo "DB Engine: " . (defined('DB_ENGINE') ? DB_ENGINE : 'none') . "\\n";
echo "wpdb class: " . get_class($wpdb) . "\\n";
$posts = $wpdb->get_results("SELECT ID, post_title FROM {$wpdb->posts} LIMIT 5");
echo "Posts found: " . count($posts) . "\\n";
foreach ($posts as $p) {
    echo "  #{$p->ID}: {$p->post_title}\\n";
}
"""

diag_file = WP_DIR / "diag.php"
diag_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(diag_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
