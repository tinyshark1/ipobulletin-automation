<?php
/**
 * Test for N36-1: General API slug resolver and N36-2 formatting helpers.
 */


if ( ! defined( 'MINUTE_IN_SECONDS' ) ) define( 'MINUTE_IN_SECONDS', 60 );
if ( ! defined( 'HOUR_IN_SECONDS' ) ) define( 'HOUR_IN_SECONDS', 3600 );
if ( ! defined( 'DAY_IN_SECONDS' ) ) define( 'DAY_IN_SECONDS', 86400 );
if ( ! defined( 'WEEK_IN_SECONDS' ) ) define( 'WEEK_IN_SECONDS', 604800 );

if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/../' );
}

if ( ! function_exists( 'get_template_directory' ) ) {
	function get_template_directory() {
		return dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409';
	}
}
if ( ! function_exists( 'sanitize_title' ) ) {
	function sanitize_title( $title ) {
		$s = strtolower( trim( $title ) );
		$s = preg_replace( '/[^a-z0-9-]+/', '-', $s );
		return trim( $s, '-' );
	}
}

if ( ! function_exists( 'add_shortcode' ) ) { function add_shortcode( $tag, $cb ) { return true; } }
if ( ! function_exists( 'add_theme_support' ) ) { function add_theme_support( $f ) { return true; } }
if ( ! function_exists( 'register_nav_menus' ) ) { function register_nav_menus( $m ) { return true; } }

if ( ! function_exists( 'add_action' ) ) {
	function add_action( $tag, $callback, $priority = 10, $accepted_args = 1 ) { return true; }
}
if ( ! function_exists( 'add_filter' ) ) {
	function add_filter( $tag, $callback, $priority = 10, $accepted_args = 1 ) { return true; }
}
if ( ! function_exists( 'apply_filters' ) ) {
	function apply_filters( $tag, $value ) { return $value; }
}
if ( ! function_exists( 'get_post_meta' ) ) {
	function get_post_meta( $id, $key, $single = false ) { return ''; }
}
if ( ! function_exists( 'get_term_meta' ) ) {
	function get_term_meta( $id, $key, $single = false ) { return ''; }
}
if ( ! function_exists( 'update_post_meta' ) ) {
	function update_post_meta( $id, $key, $val ) { return true; }
}
if ( ! function_exists( 'update_term_meta' ) ) {
	function update_term_meta( $id, $key, $val ) { return true; }
}
if ( ! function_exists( '__' ) ) {
	function __( $text, $domain = 'default' ) { return $text; }
}
if ( ! function_exists( '_e' ) ) {
	function _e( $text, $domain = 'default' ) { echo $text; }
}
if ( ! function_exists( 'esc_html__' ) ) {
	function esc_html__( $text, $domain = 'default' ) { return $text; }
}
if ( ! function_exists( 'esc_html_e' ) ) {
	function esc_html_e( $text, $domain = 'default' ) { echo $text; }
}
if ( ! function_exists( 'esc_attr' ) ) {
	function esc_attr( $text ) { return htmlspecialchars( (string) $text, ENT_QUOTES ); }
}
if ( ! function_exists( 'esc_html' ) ) {
	function esc_html( $text ) { return htmlspecialchars( (string) $text, ENT_QUOTES ); }
}
if ( ! function_exists( 'esc_url' ) ) {
	function esc_url( $url ) { return $url; }
}
if ( ! function_exists( 'home_url' ) ) {
	function home_url( $path = '' ) { return 'https://ipobulletin.com' . $path; }
}

require_once __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php';

echo "Running N36 API slug resolver and formatting tests...\n";

// Test 1: Normalize company name
$n1 = ipob_normalize_company_name( 'Bombay Coated And Special Steels Limited' );
$n2 = ipob_normalize_company_name( 'Bombay Coated & Special Steels Ltd' );
$n3 = ipob_normalize_company_name( 'Bombay Coated and Special Steels' );
assert( $n1 === 'bombaycoatedspecialsteels', "Normalize failed: got $n1" );
assert( $n1 === $n2, "Normalize equality failed for $n1 vs $n2" );
assert( $n1 === $n3, "Normalize equality failed for $n1 vs $n3" );
echo "[PASS] ipob_normalize_company_name correctly standardizes names with 'and', '&', 'Limited', 'Ltd'.\n";

// Test 2: Formatting company title
$t1 = ipob_format_company_title( 'BOMBAY COATED AND SPECIAL STEELS LIMITED' );
assert( $t1 === 'Bombay Coated and Special Steels Limited', "Title casing failed: got '$t1'" );
$t2 = ipob_format_company_title( 'eaaa india alternatives' );
assert( $t2 === 'EAAA India Alternatives', "Acronym casing failed: got '$t2'" );
$t3 = ipob_format_company_title( 'SMC GLOBAL SECURITIES LIMITED' );
assert( $t3 === 'SMC Global Securities Limited', "Acronym casing failed: got '$t3'" );
echo "[PASS] ipob_format_company_title preserves lowercase 'and', 'of', 'for' and uppercase acronyms (EAAA, SMC).\n";

// Test 3: Indian currency formatting
$c1 = ipob_format_indian_currency( 208936 );
assert( $c1 === '₹2,08,936', "Currency format failed: got '$c1'" );
$c2 = ipob_format_indian_currency( 1014832 );
assert( $c2 === '₹10,14,832', "Currency format failed: got '$c2'" );
$c3 = ipob_format_indian_currency( 14924 );
assert( $c3 === '₹14,924', "Currency format failed: got '$c3'" );
echo "[PASS] ipob_format_indian_currency correctly formats Indian lakh/crore digit grouping.\n";

// Test 4: General resolver with mock API rows
// Mock global store in option or test harness
$mock_rows = array(
	array(
		'id' => 101,
		'name' => 'Bombay Coated and Special Steels Limited',
		'slug' => 'bombay-coated-and-special-steels',
		'status' => 'open',
		'price_band' => '₹78 to ₹82',
		'lot_size' => 182,
		'gmp' => 7,
		'subscription' => 3.78,
	),
	array(
		'id' => 102,
		'name' => 'EAAA India Alternatives',
		'slug' => 'eaaa-india-alternatives',
		'status' => 'open',
		'symbol' => 'EDELALTS',
		'price_band' => '₹100 to ₹105',
		'lot_size' => 100,
	),
);

// Mock ipob_data_get to return mock_rows
function ipob_data_get() {
	global $mock_rows;
	return array(
		'updated_at' => gmdate( 'c' ),
		'data' => array(
			'ipos' => $mock_rows,
			'gmp' => $mock_rows,
		),
	);
}

// Bombay Coated lookup
$bcssl_res = ipob_resolve_company_api_row( 'Bombay Coated And Special Steels Limited', 'bcssl-ipo', 0, 'term' );
assert( ! empty( $bcssl_res ), "Bombay Coated failed to resolve!" );
assert( $bcssl_res['slug'] === 'bombay-coated-and-special-steels', "Bombay Coated resolved to wrong slug: " . $bcssl_res['slug'] );
echo "[PASS] Bombay Coated ('bcssl-ipo') successfully resolves to API slug 'bombay-coated-and-special-steels'.\n";

// EAAA lookup
$eaaa_res = ipob_resolve_company_api_row( 'Edelweiss Alternatives Asset Advisors Limited', 'edelalts-ipo', 0, 'term' );
assert( ! empty( $eaaa_res ), "EAAA failed to resolve!" );
assert( $eaaa_res['slug'] === 'eaaa-india-alternatives', "EAAA resolved to wrong slug: " . $eaaa_res['slug'] );
echo "[PASS] EAAA ('edelalts-ipo') successfully resolves to API slug 'eaaa-india-alternatives'.\n";

echo "ALL TESTS PASSED SUCCESSFULLY!\n";
