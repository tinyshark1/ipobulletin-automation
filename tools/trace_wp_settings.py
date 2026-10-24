import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

# Trace each section of wp-settings
TEST_PHP = """<?php
$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['SERVER_NAME'] = '127.0.0.1';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REQUEST_METHOD'] = 'GET';

define( 'ABSPATH', __DIR__ . '/' );
define( 'DB_NAME', 'wordpress' );
define( 'DB_USER', 'root' );
define( 'DB_PASSWORD', '' );
define( 'DB_HOST', 'localhost' );
define( 'DB_CHARSET', 'utf8mb4' );
define( 'DB_COLLATE', '' );

define( 'DATABASE_TYPE', 'sqlite' );
define( 'DB_ENGINE', 'sqlite' );
define( 'DB_DIR', __DIR__ . '/wp-content/database/' );
define( 'DB_FILE', '.ht.sqlite' );
$table_prefix = 'wp_';

define( 'WP_DEBUG', true );
define( 'WP_DEBUG_LOG', true );
define( 'WP_DEBUG_DISPLAY', true );
ini_set('display_errors', 1);

require_once ABSPATH . 'wp-includes/load.php';
require_once ABSPATH . 'wp-includes/default-constants.php';
wp_initial_constants();

echo "Step A: require_wp_db\\n";
require_wp_db();
echo "Step B: require_wp_db done\\n";
global $wpdb;
echo "wpdb class: " . (isset($wpdb) ? get_class($wpdb) : 'NONE') . "\\n";
echo "wpdb error: " . ($wpdb->error ? $wpdb->error : 'NONE') . "\\n";

if ( ! empty( $wpdb->error ) ) {
    echo "wpdb error is not empty!\\n";
} else {
    echo "wpdb connection successful!\\n";
}
"""

test_file = WP_DIR / "trace_settings.php"
test_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
