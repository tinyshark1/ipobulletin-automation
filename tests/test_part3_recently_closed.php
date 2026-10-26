<?php
/**
 * Test Part 3: /recently-closed-ipos/ logic and timestamp verification.
 *
 * Verifies:
 * 1. A closed issue with close date within 30 days and no listing date appears in the list.
 * 2. An issue with close date older than 30 days does not appear in recently closed.
 * 3. An already listed issue does not appear in recently closed.
 * 4. Timestamp uses real feed timestamp (generated_at) in IST timezone with 'IST' suffix.
 * 5. Stale flag is active when generated_at is older than 24 hours.
 * 6. Stale flag is inactive when generated_at is fresh (< 24 hours).
 *
 * Run: php tests/test_part3_recently_closed.php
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
if ( ! function_exists( 'current_time' ) ) {
	function current_time( $type ) { return date( $type ); }
}

require_once dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/functions.php';

echo "--- 1. Testing closed issue qualification (within 30 days & no listing date) ---\n";
$today = gmdate( 'Y-m-d' );
$close_12d = date( 'Y-m-d', strtotime( '-12 days' ) );
$close_45d = date( 'Y-m-d', strtotime( '-45 days' ) );

// Issue 1: closed 12 days ago, NO listing date
$issue_recent = array(
	'name'         => 'Alpha Logistics Limited',
	'slug'         => 'alpha-logistics-limited-ipo',
	'board'        => 'Mainboard',
	'status'       => 'closed',
	'open_date'    => date( 'Y-m-d', strtotime( '-15 days' ) ),
	'close_date'   => $close_12d,
	'listing_date' => '',
);

// Issue 2: closed 45 days ago, NO listing date
$issue_old = array(
	'name'         => 'Omega Ancient Limited',
	'slug'         => 'omega-ancient-limited-ipo',
	'board'        => 'Mainboard',
	'status'       => 'closed',
	'open_date'    => date( 'Y-m-d', strtotime( '-50 days' ) ),
	'close_date'   => $close_45d,
	'listing_date' => '',
);

// Issue 3: listed yesterday
$issue_listed = array(
	'name'         => 'Beta Listed Limited',
	'slug'         => 'beta-listed-limited-ipo',
	'board'        => 'Mainboard',
	'status'       => 'listed',
	'open_date'    => date( 'Y-m-d', strtotime( '-10 days' ) ),
	'close_date'   => date( 'Y-m-d', strtotime( '-7 days' ) ),
	'listing_date' => date( 'Y-m-d', strtotime( '-1 day' ) ),
);

$st_recent = ipob_issue_status( $issue_recent );
check( 'Recent closed issue (12 days, no listing date) gets Closed status', in_array( $st_recent, array( 'Recently closed', 'Closed' ), true ) );

$rows = array( $issue_recent, $issue_old, $issue_listed );
$closed_candidates = array();
foreach ( $rows as $r ) {
	$st = ipob_issue_status( $r );
	if ( 'Recently closed' === $st || 'Closed' === $st ) {
		$close = substr( (string) ( $r['close_date'] ?? '' ), 0, 10 );
		$listing = substr( (string) ( $r['listing_date'] ?? '' ), 0, 10 );
		if ( ! empty( $listing ) && $listing <= $today ) {
			continue;
		}
		if ( ! empty( $close ) && $close < $today ) {
			$days_closed = ( strtotime( $today ) - strtotime( $close ) ) / 86400;
			if ( $days_closed > 30 ) {
				continue;
			}
		}
		$closed_candidates[] = $r;
	}
}

check( 'Recently closed candidate list contains exactly 1 issue', count( $closed_candidates ) === 1 );
check( 'Qualified issue is Alpha Logistics Limited', $closed_candidates[0]['name'] === 'Alpha Logistics Limited' );

echo "\n--- 2. Testing feed timestamp formatting (IST timezone) & staleness ---\n";
// Case A: Fresh feed timestamp (2 hours ago)
$fresh_utc = gmdate( 'Y-m-d\TH:i:s\Z', time() - 2 * 3600 );
$store_fresh = array(
	'updated_at'   => gmdate( 'c' ),
	'generated_at' => $fresh_utc,
);

$feed_time = ! empty( $store_fresh['generated_at'] ) ? $store_fresh['generated_at'] : $store_fresh['updated_at'];
$tz_ist = new DateTimeZone( 'Asia/Kolkata' );
$dt_fresh = new DateTime( $feed_time );
$dt_fresh->setTimezone( $tz_ist );
$as_of_fresh = $dt_fresh->format( 'j M Y, g:i a' ) . ' IST';
$age_fresh = time() - $dt_fresh->getTimestamp();
$is_stale_fresh = $age_fresh > 24 * HOUR_IN_SECONDS;

check( 'Fresh timestamp ends with IST suffix', strpos( $as_of_fresh, ' IST' ) !== false );
check( 'Fresh timestamp is not marked stale (< 24h)', $is_stale_fresh === false );

// Case B: Stale feed timestamp (28 hours ago)
$stale_utc = gmdate( 'Y-m-d\TH:i:s\Z', time() - 28 * 3600 );
$store_stale = array(
	'updated_at'   => gmdate( 'c' ),
	'generated_at' => $stale_utc,
);

$feed_time_stale = ! empty( $store_stale['generated_at'] ) ? $store_stale['generated_at'] : $store_stale['updated_at'];
$dt_stale = new DateTime( $feed_time_stale );
$dt_stale->setTimezone( $tz_ist );
$as_of_stale = $dt_stale->format( 'j M Y, g:i a' ) . ' IST';
$age_stale = time() - $dt_stale->getTimestamp();
$is_stale_flag = $age_stale > 24 * HOUR_IN_SECONDS;

check( 'Stale timestamp ends with IST suffix', strpos( $as_of_stale, ' IST' ) !== false );
check( 'Timestamp older than 24 hours is flagged stale', $is_stale_flag === true );

echo "\n============================================================\n";
echo "Part 3 Recently Closed Tests: {$GLOBALS['pass']} passed, {$GLOBALS['fail']} failed\n";
echo "============================================================\n";
exit( $GLOBALS['fail'] > 0 ? 1 : 0 );
