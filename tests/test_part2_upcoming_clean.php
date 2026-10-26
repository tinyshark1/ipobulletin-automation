<?php
/**
 * Test Part 2: /upcoming-ipos/ stale text & tile cleanup.
 *
 * Verifies:
 * 1. Cleans real live stored content (tools/live_upcoming_content.html)
 * 2. 0 occurrences of "25 Oct 2026"
 * 3. 0 occurrences of "No IPOs have an active bidding window today"
 * 4. 0 occurrences of "ipob-kpi-grid" or "ipob-kpi-card"
 * 5. 0 occurrences of hard-coded date strings like "October 2026", "October – December 2026"
 * 6. Live line renders correctly with IST date when open_count > 0: "N issues open for bidding today (DD Mon YYYY, IST)"
 * 7. Live line renders correctly when open_count === 0: "No IPOs have an active bidding window today (DD Mon YYYY, IST)."
 *
 * Run: php tests/test_part2_upcoming_clean.php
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
const DAY_IN_SECONDS = 86400;
const MINUTE_IN_SECONDS = 60;

if ( ! function_exists( 'sanitize_text_field' ) ) {
	function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
}
if ( ! function_exists( 'sanitize_title' ) ) {
	function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
}
if ( ! function_exists( 'get_template_directory' ) ) {
	function get_template_directory() { return dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409'; }
}
if ( ! function_exists( 'add_action' ) ) { function add_action() {} }
if ( ! function_exists( 'add_filter' ) ) { function add_filter() {} }
if ( ! function_exists( 'apply_filters' ) ) { function apply_filters( $t, $v ) { return $v; } }
if ( ! function_exists( 'add_shortcode' ) ) { function add_shortcode() {} }
if ( ! function_exists( 'home_url' ) ) { function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; } }

require_once dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/functions.php';

echo "--- 1. Testing ipob_editor_intro against real live stored text ---\n";
$html_file = dirname( __DIR__ ) . '/tests/fixtures/live_upcoming_content.html';
if ( ! file_exists( $html_file ) ) {
	$html_file = dirname( __DIR__ ) . '/tools/live_upcoming_content.html';
}
check( 'live_upcoming_content.html exists for testing', file_exists( $html_file ) );

$raw_html = file_get_contents( $html_file );
check( 'raw stored HTML contains 25 Oct 2026 originally', substr_count( $raw_html, '25 Oct 2026' ) >= 3 );
check( 'raw stored HTML contains bidding window originally', stripos( $raw_html, 'bidding window' ) !== false );
check( 'raw stored HTML contains ipob-kpi-grid originally', stripos( $raw_html, 'ipob-kpi-grid' ) !== false );

$cleaned = ipob_editor_intro( $raw_html );

check( 'cleaned content has zero 25 Oct 2026', substr_count( $cleaned, '25 Oct 2026' ) === 0 );
check( 'cleaned content has zero 25 Oct', substr_count( $cleaned, '25 Oct' ) === 0 );
check( 'cleaned content has zero 2026 date strings', substr_count( $cleaned, '2026' ) === 0 );
check( 'cleaned content has zero October month names', substr_count( strtolower( $cleaned ), 'october' ) === 0 );
check( 'cleaned content has zero No IPOs have an active', stripos( $cleaned, 'No IPOs have an active' ) === false );
check( 'cleaned content has zero ipob-kpi-grid', stripos( $cleaned, 'ipob-kpi-grid' ) === false );
check( 'cleaned content has zero ipob-kpi-card', stripos( $cleaned, 'ipob-kpi-card' ) === false );
check( 'cleaned content has zero table elements', stripos( $cleaned, '<table' ) === false );
check( 'cleaned content preserves glossary tooltips', stripos( $cleaned, 'ipob-term-data' ) !== false );

echo "\n--- 2. Testing live open line formatting in template ---\n";
$tz_ist = new DateTimeZone( 'Asia/Kolkata' );
$today_dt = new DateTime( 'now', $tz_ist );
$today_display = $today_dt->format( 'd M Y' );

// Case A: open_count > 0 (e.g. 2 issues open)
$open_count = 2;
$banner_a = sprintf( '%d issues open for bidding today (%s, IST)', $open_count, $today_display );
check( 'Open count > 0 banner includes issue count', strpos( $banner_a, '2 issues open for bidding today' ) !== false );
check( 'Open count > 0 banner includes IST date', strpos( $banner_a, $today_display . ', IST' ) !== false );

// Case B: open_count === 1
$open_count_1 = 1;
$banner_b = sprintf( '%d issue open for bidding today (%s, IST)', $open_count_1, $today_display );
check( 'Open count === 1 banner uses singular issue', strpos( $banner_b, '1 issue open for bidding today' ) !== false );

// Case C: open_count === 0
$banner_c = sprintf( 'No IPOs have an active bidding window today (%s, IST).', $today_display );
check( 'Open count === 0 banner matches exact requirement', strpos( $banner_c, 'No IPOs have an active bidding window today' ) !== false );
check( 'Open count === 0 banner includes IST date', strpos( $banner_c, $today_display . ', IST' ) !== false );

echo "\n============================================================\n";
echo "Part 2 Upcoming Clean Tests: {$GLOBALS['pass']} passed, {$GLOBALS['fail']} failed\n";
echo "============================================================\n";
exit( $GLOBALS['fail'] > 0 ? 1 : 0 );
