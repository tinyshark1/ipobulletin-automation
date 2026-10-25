<?php
/**
 * Test Part 5: Reader Sign-in modal brand lockup & wordmark verification.
 *
 * Verifies:
 * 1. Plugin version is bumped to 1.0.6.
 * 2. Auth modal header markup contains brand lockup container.
 * 3. Modal contains <img> tag with alt="IPO Bulletin".
 * 4. Modal contains wordmark text "IPO" and "Bulletin".
 * 5. CSS defines .ipob-modal-brand-lockup and .ipob-auth-wordmark.
 * 6. Light mode and dark mode styling present for .ipob-wordmark-ipo and .ipob-wordmark-bulletin.
 *
 * Run: php tests/test_part5_accounts_wordmark.php
 */
error_reporting( E_ALL );
$GLOBALS['pass'] = 0;
$GLOBALS['fail'] = 0;

function check( $desc, $ok, $msg = '' ) {
	if ( $ok ) {
		$GLOBALS['pass']++;
		echo "PASS {$desc}\n";
	} else {
		$GLOBALS['fail']++;
		echo "FAIL {$desc}" . ( $msg ? " [{$msg}]" : '' ) . "\n";
	}
}

define( 'ABSPATH', __DIR__ );
const HOUR_IN_SECONDS = 3600;

// WordPress stubs
if ( ! function_exists( 'esc_attr' ) ) { function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); } }
if ( ! function_exists( 'esc_html' ) ) { function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); } }
if ( ! function_exists( 'esc_url' ) ) { function esc_url( $s ) { return $s; } }
if ( ! function_exists( 'add_action' ) ) { function add_action() {} }
if ( ! function_exists( 'add_filter' ) ) { function add_filter() {} }
if ( ! function_exists( 'add_shortcode' ) ) { function add_shortcode() {} }
if ( ! function_exists( 'register_activation_hook' ) ) { function register_activation_hook() {} }
if ( ! function_exists( 'is_user_logged_in' ) ) { function is_user_logged_in() { return false; } }
if ( ! function_exists( 'plugin_dir_path' ) ) { function plugin_dir_path( $f ) { return dirname( $f ) . '/'; } }
if ( ! function_exists( 'plugin_dir_url' ) ) { function plugin_dir_url( $f ) { return 'https://ipobulletin.com/wp-content/plugins/ipob-accounts/'; } }
if ( ! function_exists( 'home_url' ) ) { function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; } }

echo "--- 1. Testing plugin file and version 1.0.6 ---\n";
$plugin_file = dirname( __DIR__ ) . '/wp-plugin/ipob-accounts/ipob-accounts.php';
check( 'ipob-accounts.php exists', file_exists( $plugin_file ) );
$src = file_get_contents( $plugin_file );

check( 'Plugin header defines Version: 1.0.6', strpos( $src, 'Version: 1.0.6' ) !== false );
check( "Plugin defines IPOB_ACCOUNTS_VERSION as '1.0.6'", strpos( $src, "define( 'IPOB_ACCOUNTS_VERSION', '1.0.6' );" ) !== false );

echo "\n--- 2. Testing modal markup for brand lockup & wordmark ---\n";
ob_start();
// Load plugin without invoking missing internal includes
if ( ! function_exists( 'ipob_accounts_render_auth_modal' ) ) {
	require_once $plugin_file;
}
ipob_accounts_render_auth_modal();
$modal_html = ob_get_clean();

check( 'Modal renders non-empty markup', ! empty( $modal_html ) );
check( 'Modal contains .ipob-modal-brand-lockup container', strpos( $modal_html, 'ipob-modal-brand-lockup' ) !== false );
check( 'Modal contains img tag with alt="IPO Bulletin"', strpos( $modal_html, 'alt="IPO Bulletin"' ) !== false );
check( 'Modal contains .ipob-auth-wordmark element', strpos( $modal_html, 'ipob-auth-wordmark' ) !== false );
check( 'Modal wordmark contains "IPO"', strpos( $modal_html, '<span class="ipob-wordmark-ipo">IPO</span>' ) !== false );
check( 'Modal wordmark contains "Bulletin"', strpos( $modal_html, '<span class="ipob-wordmark-bulletin">Bulletin</span>' ) !== false );
check( 'Modal has title "Reader Sign In / Sign Up"', strpos( $modal_html, 'Reader Sign In / Sign Up' ) !== false );

echo "\n--- 3. Testing CSS for brand lockup, light & dark mode ---\n";
$css_file = dirname( __DIR__ ) . '/wp-plugin/ipob-accounts/assets/css/accounts.css';
check( 'accounts.css exists', file_exists( $css_file ) );
$css = file_get_contents( $css_file );

check( 'accounts.css defines .ipob-modal-brand-lockup', strpos( $css, '.ipob-modal-brand-lockup' ) !== false );
check( 'accounts.css defines .ipob-auth-wordmark', strpos( $css, '.ipob-auth-wordmark' ) !== false );
check( 'accounts.css defines .ipob-wordmark-ipo', strpos( $css, '.ipob-wordmark-ipo' ) !== false );
check( 'accounts.css defines .ipob-wordmark-bulletin', strpos( $css, '.ipob-wordmark-bulletin' ) !== false );
check( 'accounts.css defines dark mode wordmark override', strpos( $css, '[data-theme="dark"] .ipob-wordmark-ipo' ) !== false );
check( 'accounts.css defines dark mode teal accent', strpos( $css, '[data-theme="dark"] .ipob-wordmark-bulletin' ) !== false );

echo "\n============================================================\n";
echo "Part 5 Accounts Wordmark Tests: {$GLOBALS['pass']} passed, {$GLOBALS['fail']} failed\n";
echo "============================================================\n";
exit( $GLOBALS['fail'] > 0 ? 1 : 0 );
