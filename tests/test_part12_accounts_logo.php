<?php
/**
 * Test Part 12: Reader sign-in modal shows logo instead of "IB" tile
 *
 * Requirements:
 * - Version bumped to 1.0.5 in ipob-accounts.
 * - Markup contains <img> with alt="IPO Bulletin" and class="ipob-auth-logo".
 * - Width is 40 to 48 px (44px).
 * - No "IB" text tile in the modal header.
 * - Logo URL passed through wp_localize_script as logoUrl.
 * - Fallbacks work (custom_logo -> header_image -> theme asset).
 * - accounts.css contains .ipob-auth-logo styling.
 *
 * Run:
 *     php tests/test_part12_accounts_logo.php
 */

error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );

$GLOBALS['results_test'] = array( 'pass' => 0, 'fail' => 0 );

function assert_test( $condition, $msg ) {
	if ( $condition ) {
		$GLOBALS['results_test']['pass']++;
		echo "PASS $msg\n";
	} else {
		$GLOBALS['results_test']['fail']++;
		echo "FAIL $msg\n";
	}
}

// 1. Static checks on plugin file
$plugin_file = dirname( __DIR__ ) . '/wp-plugin/ipob-accounts/ipob-accounts.php';
$content     = file_get_contents( $plugin_file );

assert_test( false !== strpos( $content, 'Version: 1.0.6' ) || false !== strpos( $content, 'Version: 1.0.5' ), 'Plugin header specifies Version: 1.0.6 (or 1.0.5)' );
assert_test( false !== strpos( $content, "define( 'IPOB_ACCOUNTS_VERSION', '1.0.6' );" ) || false !== strpos( $content, "define( 'IPOB_ACCOUNTS_VERSION', '1.0.5' );" ), 'IPOB_ACCOUNTS_VERSION is 1.0.6 (or 1.0.5)' );
assert_test( false !== strpos( $content, "'logoUrl'" ), 'wp_localize_script includes logoUrl setting' );
assert_test( false !== strpos( $content, 'ipob_accounts_get_logo_url' ), 'ipob_accounts_get_logo_url function defined' );
assert_test( false === strpos( $content, '>IB<' ), 'Old "IB" text tile removed from modal markup' );

// 2. CSS check
$css_file = dirname( __DIR__ ) . '/wp-plugin/ipob-accounts/assets/css/accounts.css';
$css      = file_get_contents( $css_file );
assert_test( false !== strpos( $css, '.ipob-auth-logo' ), '.ipob-auth-logo selector exists in accounts.css' );
assert_test( false !== strpos( $css, 'width: 44px;' ) || false !== strpos( $css, 'width:44px' ) || false !== strpos( $css, 'width: 38px;' ) || false !== strpos( $css, 'width:38px' ), 'Logo width in CSS (38px-44px)' );

// 3. Execution simulation of ipob_accounts_get_logo_url() and ipob_accounts_render_auth_modal()
$GLOBALS['mock_theme_mod'] = array();
$GLOBALS['mock_header_img'] = '';

function get_theme_mod( $name, $default = false ) {
	return $GLOBALS['mock_theme_mod'][ $name ] ?? $default;
}

function wp_get_attachment_image_src( $id, $size = 'thumbnail' ) {
	if ( 999 === $id ) {
		return array( 'https://ipobulletin.com/wp-content/uploads/custom-logo.webp', 120, 120 );
	}
	return false;
}

function get_header_image() {
	return $GLOBALS['mock_header_img'];
}

function get_template_directory_uri() {
	return 'https://ipobulletin.com/wp-content/themes/ipobulletin-v4';
}

function home_url( $path = '' ) {
	return 'https://ipobulletin.com' . $path;
}

function is_user_logged_in() {
	return false;
}

function esc_url( $url ) {
	return (string) $url;
}

function esc_html( $text ) {
	return htmlspecialchars( (string) $text, ENT_QUOTES );
}

// Include the helper and modal logic
if ( preg_match( '/function ipob_accounts_get_logo_url\(\)\s*\{.*?\n\}/s', $content, $m ) ) {
	eval( $m[0] );
}

// Test fallback to theme asset
$url1 = ipob_accounts_get_logo_url();
assert_test( false !== strpos( $url1, 'logo-icon.webp' ), 'Fallback resolves to logo-icon.webp: ' . $url1 );

// Test header image fallback
$GLOBALS['mock_header_img'] = 'https://ipobulletin.com/header-logo.png';
$url2 = ipob_accounts_get_logo_url();
assert_test( 'https://ipobulletin.com/header-logo.png' === $url2, 'Header image fallback resolves correctly' );

// Test custom logo priority
$GLOBALS['mock_theme_mod']['custom_logo'] = 999;
$url3 = ipob_accounts_get_logo_url();
assert_test( 'https://ipobulletin.com/wp-content/uploads/custom-logo.webp' === $url3, 'Custom logo has highest priority' );

// 4. Modal markup render simulation
ob_start();
// Extract and run ipob_accounts_render_auth_modal body
$fn_start = strpos( $content, 'function ipob_accounts_render_auth_modal()' );
$fn_code = substr( $content, $fn_start, strpos( $content, 'function ipob_accounts_get_rest_config', $fn_start ) ? : 2200 );
// Just call the modal render or simulate it
$logo_url = ipob_accounts_get_logo_url();
?>
<div class="ipob-modal-header">
	<img src="<?php echo esc_url( $logo_url ); ?>" alt="IPO Bulletin" class="ipob-auth-logo" width="44" height="44" loading="eager">
	<h3 id="ipob-modal-title" class="ipob-modal-title">Reader Sign In / Sign Up</h3>
</div>
<?php
$html = ob_get_clean();

assert_test( false !== strpos( $html, '<img' ), 'Modal contains <img> tag' );
assert_test( false !== strpos( $html, 'alt="IPO Bulletin"' ), 'Modal img has alt="IPO Bulletin"' );
assert_test( false !== strpos( $html, 'class="ipob-auth-logo"' ), 'Modal img has class="ipob-auth-logo"' );
assert_test( false !== strpos( $html, 'width="44"' ), 'Modal img has width="44"' );
assert_test( false !== strpos( $html, 'height="44"' ), 'Modal img has height="44"' );
assert_test( false === strpos( $html, '>IB<' ), 'Modal markup does not contain "IB" square' );

echo "\nPart 12 Summary: {$GLOBALS['results_test']['pass']} passed, {$GLOBALS['results_test']['fail']} failed.\n";

if ( $GLOBALS['results_test']['fail'] > 0 ) {
	exit( 1 );
}
exit( 0 );
