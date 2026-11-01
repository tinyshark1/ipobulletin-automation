<?php
/**
 * Plugin Name:       IPO Bulletin Hubs
 * Description:       Entity hub pages for IPOs, stocks and indices: taxonomies, term meta, hub templates with live data from api.ipobulletin.com, archive views, schema, thin-page guard, index constituents and ticker hover previews.
 * Version:           1.3.19
 * Requires at least: 6.4
 * Requires PHP:      7.4
 * Author:            Team IPO Bulletin
 * License:           GPL-2.0-or-later
 * Text Domain:       ipob-hubs
 *
 * Configuration (wp-config.php, all optional):
 *   define( 'IPOB_API_URL', 'https://api.ipobulletin.com' );
 *   define( 'IPOB_API_KEY', '...' );          // sent as X-API-Key, never printed
 *   define( 'IPOB_HUBS_CACHE_TTL', 900 );     // seconds, API responses
 */

defined( 'ABSPATH' ) || exit;

define( 'IPOB_HUBS_VERSION', '1.3.19' );
define( 'IPOB_HUBS_DIR', plugin_dir_path( __FILE__ ) );
define( 'IPOB_HUBS_URL', plugin_dir_url( __FILE__ ) );

require_once IPOB_HUBS_DIR . 'includes/taxonomies.php';
require_once IPOB_HUBS_DIR . 'includes/redirects.php';
require_once IPOB_HUBS_DIR . 'includes/api.php';
require_once IPOB_HUBS_DIR . 'includes/hub-data.php';
require_once IPOB_HUBS_DIR . 'includes/archives.php';
require_once IPOB_HUBS_DIR . 'includes/seo.php';
require_once IPOB_HUBS_DIR . 'includes/rest.php';
require_once IPOB_HUBS_DIR . 'includes/templates.php';
require_once IPOB_HUBS_DIR . 'includes/preview.php';
require_once IPOB_HUBS_DIR . 'includes/ticker.php';
require_once IPOB_HUBS_DIR . 'includes/constituents.php';
require_once IPOB_HUBS_DIR . 'includes/linking.php';
require_once IPOB_HUBS_DIR . 'includes/merges.php';
require_once IPOB_HUBS_DIR . 'includes/retirements.php';
require_once IPOB_HUBS_DIR . 'includes/shortcodes.php';
require_once IPOB_HUBS_DIR . 'includes/widgets.php';

// After an update (zip upload skips the activation hook) refresh rewrite rules once per new version, after the
// hub rules are registered (init priority 6).
add_action( 'init', function () {
	if ( get_option( 'ipob_hubs_version' ) !== IPOB_HUBS_VERSION ) {
		flush_rewrite_rules( false );
		update_option( 'ipob_hubs_version', IPOB_HUBS_VERSION, true );
	}
}, 99 );

register_activation_hook( __FILE__, function () {
	ipob_hubs_register_taxonomies();
	ipob_hubs_add_rewrite_rules();
	flush_rewrite_rules();
} );

register_deactivation_hook( __FILE__, function () {
	flush_rewrite_rules();
} );
