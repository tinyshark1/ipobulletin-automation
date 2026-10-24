import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

CHECK_PHP = """<?php
require_once __DIR__ . '/wp-load.php';
$posts = get_posts( array( 'post_type' => 'post', 'post_status' => 'any', 'numberposts' => 20 ) );
echo "Total posts: " . count( $posts ) . "\\n";
foreach ( $posts as $p ) {
    echo "ID: " . $p->ID . " | Slug: " . $p->post_name . " | Title: " . $p->post_title . "\\n";
}
"""

check_file = WP_DIR / "check_posts.php"
check_file.write_text(CHECK_PHP, encoding="utf-8")
res = subprocess.run([str(PHP_EXE), str(check_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print(res.stdout)
if res.stderr:
    print("Stderr:", res.stderr)
