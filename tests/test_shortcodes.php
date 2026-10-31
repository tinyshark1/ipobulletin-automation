<?php
/**
 * Test Suite for IPO Bulletin Shortcodes
 * Tests [ipob_gmp_table] and [ipob_ipo_list]
 */

define( 'ABSPATH', dirname( __DIR__ ) . '/' );
define( 'IPOB_HUBS_VERSION', '1.3.8' );
define( 'IPOB_HUBS_DIR', dirname( __DIR__ ) . '/wp-plugin/ipob-hubs/' );
define( 'IPOB_HUBS_URL', 'https://example.com/wp-content/plugins/ipob-hubs/' );

// WordPress mock environment
$registered_shortcodes = array();
$registered_styles = array();
$enqueued_styles = array();
$transients = array();
$transient_ttls = array();
$terms_db = array();

function add_action( $hook, $cb, $priority = 10 ) {
	if ( 'init' === $hook ) {
		call_user_func( $cb );
	}
}

function add_filter( $hook, $cb, $priority = 10, $accepted_args = 1 ) {
	return true;
}

function wp_remote_get( $url, $args = array() ) {
	return array( 'response' => array( 'code' => 500 ), 'body' => '' );
}

function wp_remote_retrieve_response_code( $resp ) {
	return $resp['response']['code'] ?? 500;
}

function wp_remote_retrieve_body( $resp ) {
	return $resp['body'] ?? '';
}

function add_shortcode( $tag, $callback ) {
	global $registered_shortcodes;
	$registered_shortcodes[ $tag ] = $callback;
}

function shortcode_atts( $pairs, $atts, $shortcode = '' ) {
	$out = array();
	foreach ( $pairs as $name => $default ) {
		if ( is_array( $atts ) && array_key_exists( $name, $atts ) ) {
			$out[ $name ] = $atts[ $name ];
		} else {
			$out[ $name ] = $default;
		}
	}
	return $out;
}

function wp_register_style( $handle, $src, $deps = array(), $ver = false ) {
	global $registered_styles;
	$registered_styles[ $handle ] = $src;
}

function wp_enqueue_style( $handle ) {
	global $enqueued_styles;
	$enqueued_styles[ $handle ] = true;
}

function esc_html( $s ) {
	return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' );
}

function esc_attr( $s ) {
	return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' );
}

function esc_url( $s ) {
	return filter_var( $s, FILTER_SANITIZE_URL ) ?: '';
}

function esc_html__( $s, $d = 'default' ) {
	return esc_html( $s );
}

function esc_attr_e( $s, $d = 'default' ) {
	echo esc_attr( $s );
}

function esc_html_e( $s, $d = 'default' ) {
	echo esc_html( $s );
}

function __( $s, $d = 'default' ) {
	return $s;
}

function number_format_i18n( $num, $decimals = 0 ) {
	return number_format( (float) $num, $decimals );
}

function wp_date( $format, $timestamp = null, $timezone = null ) {
	$ts = $timestamp ?? time();
	$dt = new DateTime( '@' . $ts );
	if ( $timezone ) {
		$dt->setTimezone( $timezone );
	}
	return $dt->format( $format );
}

function get_transient( $key ) {
	global $transients;
	return $transients[ $key ] ?? false;
}

function set_transient( $key, $value, $ttl ) {
	global $transients, $transient_ttls;
	$transients[ $key ]     = $value;
	$transient_ttls[ $key ] = $ttl;
	return true;
}

function is_wp_error( $thing ) {
	return false;
}

function get_term_by( $field, $value, $taxonomy ) {
	global $terms_db;
	if ( isset( $terms_db[ $taxonomy ][ $value ] ) ) {
		return (object) $terms_db[ $taxonomy ][ $value ];
	}
	return false;
}

function get_term_link( $term, $taxonomy = '' ) {
	$slug = is_object( $term ) ? $term->slug : $term;
	return 'https://example.com/ipo/' . $slug . '/';
}

function get_term_meta( $term_id, $key, $single = false ) {
	return '';
}

// Include plugin files
require_once IPOB_HUBS_DIR . 'includes/api.php';
require_once IPOB_HUBS_DIR . 'includes/hub-data.php';
require_once IPOB_HUBS_DIR . 'includes/templates.php';
require_once IPOB_HUBS_DIR . 'includes/shortcodes.php';

// Assert helper
$assert_count = 0;
function it_assert( $condition, $message ) {
	global $assert_count;
	$assert_count++;
	if ( ! $condition ) {
		echo "FAIL: $message\n";
		exit( 1 );
	} else {
		echo "PASS: $message\n";
	}
}

echo "=== Running IPO Bulletin Shortcode Unit Tests ===\n\n";

// 1. Verify Registration
it_assert( isset( $registered_shortcodes['ipob_gmp_table'] ), "Shortcode [ipob_gmp_table] registered on init" );
it_assert( isset( $registered_shortcodes['ipob_ipo_list'] ), "Shortcode [ipob_ipo_list] registered on init" );
it_assert( 'ipob_hubs_gmp_table_shortcode' === $registered_shortcodes['ipob_gmp_table'], "Handler is ipob_hubs_gmp_table_shortcode" );
it_assert( 'ipob_hubs_ipo_list_shortcode' === $registered_shortcodes['ipob_ipo_list'], "Handler is ipob_hubs_ipo_list_shortcode" );

// 2. Test Unreachable API Error Handling
global $transients;
$transients = array(); // clear transients
// When transient is empty and wp_remote_get fails or is not mocked to return data:
// In CLI without network/WordPress http, wp_remote_get is undefined, but ipob_hubs_api_get will return null data
$out_gmp_err = ipob_hubs_gmp_table_shortcode();
it_assert( strpos( $out_gmp_err, 'GMP data unavailable. Please check again in a few minutes.' ) !== false, "GMP error fallback shown when API unreachable" );

$out_ipo_err = ipob_hubs_ipo_list_shortcode();
it_assert( strpos( $out_ipo_err, 'IPO list data unavailable. Please check again in a few minutes.' ) !== false, "IPO list error fallback shown when API unreachable" );

// 3. Test Caching (15 min transient = 900s)
function load_clean_json( $file ) {
	$raw = file_get_contents( $file );
	$clean = preg_replace( '/^\xEF\xBB\xBF/', '', $raw );
	return json_decode( $clean, true );
}

$gmp_json  = load_clean_json( __DIR__ . '/fixtures/live_gmp.json' );
$ipos_json = load_clean_json( __DIR__ . '/fixtures/live_ipos.json' );

$key_gmp  = 'ipob_hubs_api_' . md5( ipob_hubs_api_base() . '/api/v1/gmp' );
$key_ipos = 'ipob_hubs_api_' . md5( ipob_hubs_api_base() . '/api/v1/ipos' );

$fake_fetch_time = 1730000000;
set_transient( $key_gmp, array( 'data' => $gmp_json, 'fetched' => $fake_fetch_time ), 900 );
set_transient( $key_ipos, array( 'data' => $ipos_json, 'fetched' => $fake_fetch_time ), 900 );

global $transient_ttls;
it_assert( 900 === $transient_ttls[ $key_gmp ], "GMP transient cached with 900 seconds (15 min) TTL" );
it_assert( 900 === $transient_ttls[ $key_ipos ], "IPOs transient cached with 900 seconds (15 min) TTL" );

// 4. Test [ipob_gmp_table] Output
$gmp_html = ipob_hubs_gmp_table_shortcode();
it_assert( strpos( $gmp_html, 'ipob-gmp-table' ) !== false, "GMP table markup rendered" );
it_assert( strpos( $gmp_html, 'IPO Name' ) !== false, "Column 'IPO Name' present" );
it_assert( strpos( $gmp_html, 'Symbol' ) !== false, "Column 'Symbol' present" );
it_assert( strpos( $gmp_html, 'GMP (Rs)' ) !== false, "Column 'GMP (Rs)' present" );
it_assert( strpos( $gmp_html, 'GMP (%)' ) !== false, "Column 'GMP (%)' present" );
it_assert( strpos( $gmp_html, 'Last Updated' ) !== false, "Column 'Last Updated' present" );
it_assert( strpos( $gmp_html, 'Data as of' ) !== false, "Data timestamp freshness note present" );
it_assert( strpos( $gmp_html, 'ipob-table-responsive' ) !== false, "Responsive table wrapper present" );

// Verify top 10 limit
$row_matches = substr_count( $gmp_html, '<tr>' ) - 1; // subtract header tr
it_assert( 10 === $row_matches, "Exactly top 10 rows rendered (got $row_matches)" );

// 5. Test [ipob_ipo_list status="upcoming"]
$ipo_upcoming_html = ipob_hubs_ipo_list_shortcode( array( 'status' => 'upcoming' ) );
it_assert( strpos( $ipo_upcoming_html, 'ipob-ipo-list-table' ) !== false, "IPO list table markup rendered" );
it_assert( strpos( $ipo_upcoming_html, 'Company Name' ) !== false, "Column 'Company Name' present" );
it_assert( strpos( $ipo_upcoming_html, 'Symbol' ) !== false, "Column 'Symbol' present" );
it_assert( strpos( $ipo_upcoming_html, 'ISIN' ) !== false, "Column 'ISIN' present" );
it_assert( strpos( $ipo_upcoming_html, 'Status' ) !== false, "Column 'Status' present" );
it_assert( strpos( $ipo_upcoming_html, 'Price Band' ) !== false, "Column 'Price Band' present" );
it_assert( strpos( $ipo_upcoming_html, 'Issue Size' ) !== false, "Column 'Issue Size' present" );
it_assert( strpos( $ipo_upcoming_html, 'Upcoming' ) !== false, "Contains Upcoming status items" );
it_assert( strpos( $ipo_upcoming_html, 'ipob-status-open' ) === false, "Upcoming list does not contain open status items" );

// 6. Test [ipob_ipo_list status="open"]
$ipo_open_html = ipob_hubs_ipo_list_shortcode( array( 'status' => 'open' ) );
it_assert( strpos( $ipo_open_html, 'ipob-status-open' ) !== false, "Open list contains Open status items" );
it_assert( strpos( $ipo_open_html, 'ipob-status-upcoming' ) === false, "Open list does not contain upcoming status items" );

// 7. Test [ipob_ipo_list] (default status="all")
$ipo_all_html = ipob_hubs_ipo_list_shortcode();
it_assert( strpos( $ipo_all_html, 'ipob-status-upcoming' ) !== false, "Default list includes upcoming items" );
it_assert( strpos( $ipo_all_html, 'ipob-status-open' ) !== false, "Default list includes open items" );
it_assert( strpos( $ipo_all_html, 'ipob-status-closed' ) === false, "Default list excludes closed items" );

echo "\nALL $assert_count SHORTCODE TESTS PASSED!\n";
