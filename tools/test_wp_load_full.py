import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['SERVER_NAME'] = '127.0.0.1';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REQUEST_METHOD'] = 'GET';

require_once __DIR__ . '/wp-load.php';

echo "WordPress loaded successfully!\\n";
echo "Current theme: " . get_stylesheet() . "\\n";
echo "Site URL: " . get_site_url() . "\\n";

$posts = get_posts(array('post_type' => 'post', 'numberposts' => 5));
echo "Published posts: " . count($posts) . "\\n";
foreach ($posts as $p) {
    echo " - #" . $p->ID . ": " . $p->post_title . "\\n";
}
"""

test_file = WP_DIR / "test_full_boot.php"
test_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
