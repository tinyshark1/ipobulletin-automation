from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WP_DIR = ROOT / "scratch" / "wordpress"
DB_FILE = WP_DIR / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"

db_file_posix = DB_FILE.as_posix()

wp_config = WP_DIR / "wp-config.php"
config_content = f"""<?php
define( 'DB_NAME', 'wordpress' );
define( 'DB_USER', 'root' );
define( 'DB_PASSWORD', '' );
define( 'DB_HOST', 'localhost' );
define( 'DB_CHARSET', 'utf8mb4' );
define( 'DB_COLLATE', '' );

define( 'DATABASE_TYPE', 'sqlite' );
define( 'DB_ENGINE', 'sqlite' );
define( 'DB_PATH', '{db_file_posix}' );
define( 'FQDB', '{db_file_posix}' );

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

if ( ! defined( 'ABSPATH' ) ) {{
	define( 'ABSPATH', __DIR__ . '/' );
}}

require_once ABSPATH . 'wp-settings.php';
"""
wp_config.write_text(config_content, encoding="utf-8")
print(f"Updated wp-config.php with explicit DB_PATH: {db_file_posix}")
