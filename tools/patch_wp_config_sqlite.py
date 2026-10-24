from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WP_DIR = ROOT / "scratch" / "wordpress"

# 1. Update wp-content/db.php
db_php = WP_DIR / "wp-content" / "db.php"
db_content = f"""<?php
define( 'SQLITE_DB_DROPIN_VERSION', '1.8.0' );
$sqlite_plugin_implementation_folder_path = WP_CONTENT_DIR . '/plugins/sqlite-database-integration';

if ( ! file_exists( $sqlite_plugin_implementation_folder_path . '/wp-includes/sqlite/db.php' ) ) {{
    return;
}}

if ( ! defined( 'DATABASE_TYPE' ) ) {{
    define( 'DATABASE_TYPE', 'sqlite' );
}}

if ( ! defined( 'DB_ENGINE' ) ) {{
    define( 'DB_ENGINE', 'sqlite' );
}}

require_once $sqlite_plugin_implementation_folder_path . '/wp-includes/sqlite/db.php';
"""
db_php.write_text(db_content, encoding="utf-8")
print("Updated wp-content/db.php")

# 2. Update wp-config.php
wp_config = WP_DIR / "wp-config.php"
config_content = """<?php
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
define( 'WP_DEBUG_DISPLAY', false );
@ini_set( 'display_errors', 0 );

define( 'AUTH_KEY',         'unique_auth_key_18oct2026' );
define( 'SECURE_AUTH_KEY',  'unique_sec_key_18oct2026' );
define( 'LOGGED_IN_KEY',    'unique_log_key_18oct2026' );
define( 'NONCE_KEY',        'unique_non_key_18oct2026' );
define( 'AUTH_SALT',        'unique_salt_key_18oct2026' );
define( 'SECURE_AUTH_SALT', 'unique_ssalt_key_18oct2026' );
define( 'LOGGED_IN_SALT',   'unique_lsalt_key_18oct2026' );
define( 'NONCE_SALT',       'unique_nsalt_key_18oct2026' );

if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/' );
}

require_once ABSPATH . 'wp-settings.php';
"""
wp_config.write_text(config_content, encoding="utf-8")
print("Updated wp-config.php")
