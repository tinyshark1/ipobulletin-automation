import os
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRATCH = ROOT / "scratch"
WP_DIR = SCRATCH / "wordpress"
WP_ZIP = SCRATCH / "wordpress-latest.zip"
SQLITE_ZIP = SCRATCH / "sqlite-database-integration.zip"

WP_DIR.mkdir(parents=True, exist_ok=True)

# 1. Download WordPress
if not (WP_DIR / "wp-load.php").exists():
    if not WP_ZIP.exists():
        print("Downloading WordPress latest from wordpress.org...")
        urllib.request.urlretrieve("https://wordpress.org/latest.zip", WP_ZIP)
        print(f"Downloaded WordPress ({WP_ZIP.stat().st_size:,} bytes).")

    print(f"Extracting WordPress to {SCRATCH}...")
    with zipfile.ZipFile(WP_ZIP, "r") as zf:
        zf.extractall(SCRATCH)
    print("Extracted WordPress successfully.")

# 2. Download SQLite Database Integration plugin
plugins_dir = WP_DIR / "wp-content" / "plugins"
plugins_dir.mkdir(parents=True, exist_ok=True)
sqlite_dir = plugins_dir / "sqlite-database-integration"

if not sqlite_dir.exists():
    if not SQLITE_ZIP.exists():
        print("Downloading sqlite-database-integration plugin...")
        urllib.request.urlretrieve("https://downloads.wordpress.org/plugin/sqlite-database-integration.zip", SQLITE_ZIP)
        print("Downloaded SQLite plugin.")

    print(f"Extracting SQLite plugin...")
    with zipfile.ZipFile(SQLITE_ZIP, "r") as zf:
        zf.extractall(plugins_dir)
    print("Extracted SQLite plugin.")

# 3. Setup db.php for SQLite
db_php = WP_DIR / "wp-content" / "db.php"
sqlite_db_copy = sqlite_dir / "db.copy"
if sqlite_db_copy.exists() and not db_php.exists():
    shutil.copy2(sqlite_db_copy, db_php)
    print("Copied db.copy to wp-content/db.php.")

# 4. Copy / sync theme and plugins
theme_dst = WP_DIR / "wp-content" / "themes" / "ipobulletin-v4"
if theme_dst.exists():
    shutil.rmtree(theme_dst)
shutil.copytree(ROOT / "wp-theme" / "ipobulletin-v4", theme_dst)
print("Synced ipobulletin-v4 into wp-content/themes.")

hubs_dst = plugins_dir / "ipob-hubs"
if hubs_dst.exists():
    shutil.rmtree(hubs_dst)
shutil.copytree(ROOT / "wp-plugin" / "ipob-hubs", hubs_dst)
print("Synced ipob-hubs into wp-content/plugins.")

accounts_dst = plugins_dir / "ipob-accounts"
if accounts_dst.exists():
    shutil.rmtree(accounts_dst)
shutil.copytree(ROOT / "wp-plugin" / "ipob-accounts", accounts_dst)
print("Synced ipob-accounts into wp-content/plugins.")

# 5. Create wp-config.php
wp_config = WP_DIR / "wp-config.php"
config_content = """<?php
define( 'DB_NAME', 'wordpress' );
define( 'DB_USER', 'root' );
define( 'DB_PASSWORD', '' );
define( 'DB_HOST', 'localhost' );
define( 'DB_CHARSET', 'utf8mb4' );
define( 'DB_COLLATE', '' );

$table_prefix = 'wp_';

define( 'WP_DEBUG', true );
define( 'WP_DEBUG_LOG', true );
define( 'WP_DEBUG_DISPLAY', false );
@ini_set( 'display_errors', 0 );

define( 'AUTH_KEY',         'put your unique phrase here' );
define( 'SECURE_AUTH_KEY',  'put your unique phrase here' );
define( 'LOGGED_IN_KEY',    'put your unique phrase here' );
define( 'NONCE_KEY',        'put your unique phrase here' );
define( 'AUTH_SALT',        'put your unique phrase here' );
define( 'SECURE_AUTH_SALT', 'put your unique phrase here' );
define( 'LOGGED_IN_SALT',   'put your unique phrase here' );
define( 'NONCE_SALT',       'put your unique phrase here' );

if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/' );
}

require_once ABSPATH . 'wp-settings.php';
"""
wp_config.write_text(config_content, encoding="utf-8")
print("Configured wp-config.php with WP_DEBUG and WP_DEBUG_LOG enabled.")
print("[SUCCESS] Local WordPress environment ready!")
