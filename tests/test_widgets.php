<?php
/**
 * Test Suite for IPO Bulletin Widgets (N37)
 * Tests [ipob_gmp_table] and [ipob_ipo_list] with fixtures and edge cases.
 */

define( 'ABSPATH', __DIR__ . '/../' );
define( 'IPOB_HUBS_VERSION', '1.3.19' );

// Mock WordPress functions
$registered_styles = array();
$enqueued_styles = array();
$shortcodes = array();

function add_action( $hook, $cb, $priority = 10 ) {}
function wp_register_style( $handle, $src, $deps = array(), $ver = false ) {
	global $registered_styles;
	$registered_styles[ $handle ] = $src;
}
function wp_enqueue_style( $handle ) {
	global $enqueued_styles;
	$enqueued_styles[ $handle ] = true;
}
function plugins_url( $path, $plugin ) {
	return 'http://example.com/wp-content/plugins/ipob-hubs/' . ltrim( $path, '/' );
}
function shortcode_atts( $pairs, $atts, $shortcode = '' ) {
	$out = array();
	foreach ( $pairs as $name => $default ) {
		if ( array_key_exists( $name, (array) $atts ) ) {
			$out[ $name ] = $atts[ $name ];
		} else {
			$out[ $name ] = $default;
		}
	}
	return $out;
}
function add_shortcode( $tag, $callback ) {
	global $shortcodes;
	$shortcodes[ $tag ] = $callback;
}
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' ); }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' ); }
function esc_url( $s ) { return (string) $s; }

// Global mock for API responses
$mock_api_responses = array();
function set_mock_api( $path, $response ) {
	global $mock_api_responses;
	$mock_api_responses[ $path ] = $response;
}

function ipob_hubs_api_get( $path, $ttl = null ) {
	global $mock_api_responses;
	if ( isset( $mock_api_responses[ $path ] ) ) {
		return $mock_api_responses[ $path ];
	}
	return array( 'data' => null, 'fetched' => time() );
}

function term_exists( $slug, $taxonomy ) {
	if ( in_array( $slug, array( 'paras-healthcare', 'bombay-coated-and-special-steels', 'hgs' ), true ) ) {
		return 101;
	}
	return null;
}
function get_term_link( $term, $taxonomy ) {
	return 'http://example.com/ipo/' . $term . '/';
}
function is_wp_error( $thing ) { return false; }

require_once __DIR__ . '/../wp-plugin/ipob-hubs/includes/widgets.php';

// Assert helper
$total_tests = 0;
$passed_tests = 0;
function it( $desc, $cond ) {
	global $total_tests, $passed_tests;
	$total_tests++;
	if ( $cond ) {
		$passed_tests++;
		echo "  ✓ PASS: $desc\n";
	} else {
		echo "  ✗ FAIL: $desc\n";
	}
}

echo "=== Running N37 IPO Bulletin Widgets Unit Tests ===\n\n";

// Test 1: Indian currency formatting
echo "[Group 1: Formatting Helpers]\n";
it( "Formats 150000 to ₹1,50,000", ipob_hubs_format_inr( 150000 ) === '₹1,50,000' );
it( "Formats 208936 to ₹2,08,936", ipob_hubs_format_inr( 208936 ) === '₹2,08,936' );
it( "Formats 1014832 to ₹10,14,832", ipob_hubs_format_inr( 1014832 ) === '₹10,14,832' );
it( "Formats 693 to ₹693", ipob_hubs_format_inr( 693 ) === '₹693' );
it( "Formats negative -500 to -₹500", ipob_hubs_format_inr( -500 ) === '-₹500' );
it( "Formats null to —", ipob_hubs_format_inr( null ) === '—' );
it( "Formats price band 142 to 150", ipob_hubs_format_widget_price_band( 142, 150 ) === '₹142 to ₹150' );
it( "Formats single price band 150 to ₹150", ipob_hubs_format_widget_price_band( 150, 150 ) === '₹150' );

// Test 2: Test row filtering
echo "\n[Group 2: Duplicate / Test Row Filter]\n";
$all_clean = array( 'maxwellengineering', 'hgs', 'parashealthcare' );
it( "Detects 'Maxwell Engineering Open' as duplicate test row", ipob_hubs_is_duplicate_test_row( 'Maxwell Engineering Open', $all_clean ) === true );
it( "Detects 'Maxwell Engineering Upcoming' as duplicate test row", ipob_hubs_is_duplicate_test_row( 'Maxwell Engineering Upcoming', $all_clean ) === true );
it( "Allows canonical 'Maxwell Engineering Solutions Limited'", ipob_hubs_is_duplicate_test_row( 'Maxwell Engineering Solutions Limited', $all_clean ) === false );

// Test 3: Fixture Data Rendering
echo "\n[Group 3: Live Fixture Rendering]\n";
$gmp_fixture = json_decode( file_get_contents( __DIR__ . '/fixtures/api_gmp.json' ), true );
$ipos_fixture = json_decode( file_get_contents( __DIR__ . '/fixtures/api_ipos.json' ), true );

set_mock_api( '/api/v1/gmp', array( 'data' => $gmp_fixture, 'fetched' => time() ) );
set_mock_api( '/api/v1/ipos', array( 'data' => $ipos_fixture, 'fetched' => time() ) );

$gmp_out = ipob_shortcode_gmp_table( array( 'limit' => 5 ) );
it( "Renders GMP table container", strpos( $gmp_out, 'ipob-widget-gmp' ) !== false );
it( "Includes table header with Price Band, GMP (₹), Est. Listing", strpos( $gmp_out, 'GMP (₹)' ) !== false && strpos( $gmp_out, 'Est. Listing' ) !== false );
it( "Renders API's own exact disclaimer text from /api/v1/gmp", strpos( $gmp_out, 'Grey Market Premium (GMP) is unofficial, unregulated and not endorsed by SEBI or the exchanges.' ) !== false );
it( "Enqueued widgets.css", isset( $GLOBALS['enqueued_styles']['ipob-widgets'] ) );

$ipos_out = ipob_shortcode_ipo_list( array( 'status' => 'all', 'limit' => 10 ) );
it( "Renders IPO list container", strpos( $ipos_out, 'ipob-widget-ipos' ) !== false );
it( "Includes columns for Issue Size, Dates, Status", strpos( $ipos_out, 'Issue Size' ) !== false && strpos( $ipos_out, 'Status' ) !== false );

// Test 4: Edge Cases
echo "\n[Group 4: Edge Cases & Resilience]\n";

// 4A: API Down (HTTP 500, timeout -> data = null)
set_mock_api( '/api/v1/gmp', array( 'data' => null, 'fetched' => time() ) );
$err_out = ipob_shortcode_gmp_table();
it( "API down shows friendly fallback message", strpos( $err_out, 'Grey market and IPO data updating. Please refresh in a moment.' ) !== false );
it( "API down does not output empty table or error", strpos( $err_out, '<table' ) === false );

// 4B: Empty data array
set_mock_api( '/api/v1/gmp', array( 'data' => array( 'data' => array(), 'count' => 0 ), 'fetched' => time() ) );
$empty_out = ipob_shortcode_gmp_table();
it( "Empty data array shows friendly fallback message", strpos( $empty_out, 'Grey market and IPO data updating. Please refresh in a moment.' ) !== false );

// 4C: Stale timestamp (>24 h)
$stale_time = gmdate( 'Y-m-d\TH:i:s\Z', time() - 90000 ); // 25 hours ago
$stale_payload = array(
	'data' => array(
		array(
			'id' => 1,
			'ipo_name' => 'Stale Test Industries',
			'slug' => 'stale-test',
			'issue_type' => 'mainboard',
			'status' => 'bidding',
			'price_band_low' => 100,
			'price_band_high' => 105,
			'gmp' => 15,
			'gmp_pct' => 14.3,
			'estimated_listing' => 120,
			'subscribed_times' => 1.5,
			'last_updated' => $stale_time,
		)
	),
	'disclaimer' => 'Grey market premium is indicative and for educational purposes only.'
);
set_mock_api( '/api/v1/gmp', array( 'data' => $stale_payload, 'fetched' => time() ) );
$stale_out = ipob_shortcode_gmp_table( array( 'status' => 'all' ) );
it( "Overall 'Not live — last update <date>' badge present when newest row > 24h", strpos( $stale_out, 'ipob-badge-not-live' ) !== false && strpos( $stale_out, 'Not live — last update' ) !== false );
it( "Row-level stale badge present in addition to overall badge", strpos( $stale_out, 'ipob-stale-badge' ) !== false && strpos( $stale_out, 'Stale' ) !== false );
it( "Stale row has ipob-row-stale class", strpos( $stale_out, 'ipob-row-stale' ) !== false );

// 4D: Null last_updated or null gmp skipped
$null_payload = array(
	'data' => array(
		array(
			'id' => 2,
			'ipo_name' => 'Null Updated IPO',
			'slug' => 'null-updated',
			'issue_type' => 'mainboard',
			'status' => 'bidding',
			'gmp' => 20,
			'last_updated' => null,
		),
		array(
			'id' => 3,
			'ipo_name' => 'Null GMP IPO',
			'slug' => 'null-gmp',
			'issue_type' => 'mainboard',
			'status' => 'bidding',
			'gmp' => null,
			'last_updated' => gmdate( 'Y-m-d\TH:i:s\Z', time() ),
		),
		array(
			'id' => 4,
			'ipo_name' => 'Valid Row IPO',
			'slug' => 'valid-row',
			'issue_type' => 'mainboard',
			'status' => 'bidding',
			'price_band_low' => 50,
			'price_band_high' => 55,
			'gmp' => 5,
			'last_updated' => gmdate( 'Y-m-d\TH:i:s\Z', time() ),
		)
	)
);
set_mock_api( '/api/v1/gmp', array( 'data' => $null_payload, 'fetched' => time() ) );
$null_out = ipob_shortcode_gmp_table( array( 'status' => 'all' ) );
it( "Skips row with null last_updated", strpos( $null_out, 'Null Updated IPO' ) === false );
it( "Skips row with null gmp", strpos( $null_out, 'Null GMP IPO' ) === false );
it( "Renders valid row", strpos( $null_out, 'Valid Row IPO' ) !== false );

// 4E: Unknown status/type handled gracefully
$unknown_payload = array(
	'data' => array(
		array(
			'id' => 5,
			'ipo_name' => 'Unknown Status Company',
			'slug' => 'unknown-status',
			'issue_type' => 'innovative_board',
			'status' => 'pre_filing',
			'price_band_low' => null,
			'price_band_high' => null,
			'gmp' => 0,
			'gmp_pct' => null,
			'estimated_listing' => null,
			'subscribed_times' => null,
			'last_updated' => gmdate( 'Y-m-d\TH:i:s\Z', time() ),
		)
	)
);
set_mock_api( '/api/v1/gmp', array( 'data' => $unknown_payload, 'fetched' => time() ) );
$unknown_out = ipob_shortcode_gmp_table( array( 'status' => 'all', 'type' => 'all' ) );
it( "Unknown status and type render without error", strpos( $unknown_out, 'Unknown Status Company' ) !== false );
it( "Null price band shows dash", strpos( $unknown_out, '—' ) !== false );

echo "\n-------------------------------------------------\n";
echo "Total tests: $total_tests, Passed: $passed_tests, Failed: " . ( $total_tests - $passed_tests ) . "\n";

if ( $passed_tests === $total_tests ) {
	echo "ALL WIDGET TESTS PASSED!\n";
	exit( 0 );
} else {
	echo "SOME TESTS FAILED!\n";
	exit( 1 );
}
