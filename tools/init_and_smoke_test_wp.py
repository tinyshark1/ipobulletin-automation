import subprocess
import time
import urllib.request
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
DEBUG_LOG = WP_DIR / "wp-content" / "debug.log"

# PHP script to bootstrap WordPress, install tables, activate theme & plugins, create dummy content
BOOTSTRAP_PHP = """<?php
define( 'WP_INSTALLING', true );
require_once __DIR__ . '/wp-load.php';
require_once ABSPATH . 'wp-admin/includes/upgrade.php';
require_once ABSPATH . 'wp-admin/includes/plugin.php';

// Install WordPress tables if not already installed
if ( ! is_blog_installed() ) {
    wp_install( 'IPO Bulletin', 'admin', 'admin@ipobulletin.com', true, '', 'admin_password_123' );
    echo "[WP] Installed fresh WordPress database.\\n";
}

// Switch theme to ipobulletin-v4
switch_theme( 'ipobulletin-v4' );
echo "[WP] Activated theme: " . get_stylesheet() . "\\n";

// Activate plugins
activate_plugin( 'sqlite-database-integration/load.php' );
activate_plugin( 'ipob-hubs/ipob-hubs.php' );
activate_plugin( 'ipob-accounts/ipob-accounts.php' );
echo "[WP] Activated plugins.\\n";

// Ensure permalink structure is /%postname%/
global $wp_rewrite;
$wp_rewrite->set_permalink_structure( '/%postname%/' );
$wp_rewrite->flush_rules();

// Create sample pages if missing
$pages = array(
    'upcoming-ipos' => array( 'title' => 'Upcoming IPOs', 'template' => 'page-upcoming-ipos.php' ),
    'open-ipos'     => array( 'title' => 'Open IPOs', 'template' => 'page-open-ipos.php' ),
    'listed-ipos'   => array( 'title' => 'Listed IPOs', 'template' => 'page-listed-ipos.php' ),
    'gmp-updates'   => array( 'title' => 'GMP Updates', 'template' => '' ),
);

foreach ( $pages as $slug => $data ) {
    $existing = get_page_by_path( $slug );
    if ( ! $existing ) {
        $pid = wp_insert_post( array(
            'post_title'   => $data['title'],
            'post_name'    => $slug,
            'post_status'  => 'publish',
            'post_type'    => 'page',
        ) );
        if ( ! empty( $data['template'] ) ) {
            update_post_meta( $pid, '_wp_page_template', $data['template'] );
        }
        echo "[WP] Created page /{$slug}/ (ID: {$pid})\\n";
    }
}

// Create sample author
$user = get_user_by( 'slug', 'raj-verma' );
if ( ! $user ) {
    $uid = wp_insert_user( array(
        'user_login'   => 'raj-verma',
        'user_pass'    => wp_generate_password(),
        'display_name' => 'Raj Verma',
        'user_email'   => 'raj@ipobulletin.com',
        'role'         => 'editor'
    ) );
    echo "[WP] Created author Raj Verma (ID: {$uid})\\n";
}

// Create sample post
$post = get_page_by_path( 'hyundai-motor-india-ipo-analysis', OBJECT, 'post' );
if ( ! $post ) {
    $pid = wp_insert_post( array(
        'post_title'   => 'Hyundai Motor India IPO: Valuation Analysis, Sector Peer Benchmarking & Long-Term Investment Thesis',
        'post_name'    => 'hyundai-motor-india-ipo-analysis',
        'post_content' => '<p>Comprehensive financial analysis of the Hyundai Motor India initial public offering on NSE and BSE.</p>',
        'post_status'  => 'publish',
        'post_type'    => 'post',
        'post_author'  => $uid ?? 1,
    ) );
    echo "[WP] Created sample article (ID: {$pid})\\n";
}

echo "[WP BOOTSTRAP COMPLETE]\\n";
"""

def setup_db():
    bootstrap_file = WP_DIR / "bootstrap_setup.php"
    bootstrap_file.write_text(BOOTSTRAP_PHP, encoding="utf-8")
    print(f"Running WordPress bootstrap via {PHP_EXE}...")
    res = subprocess.run([str(PHP_EXE), str(bootstrap_file)], capture_output=True, text=True, cwd=str(WP_DIR))
    print(res.stdout)
    if res.returncode != 0:
        print("[ERROR] Bootstrap failed:")
        print(res.stderr)
        return False
    return True

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ok = setup_db()
    if not ok:
        sys.exit(1)
