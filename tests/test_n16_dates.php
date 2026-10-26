<?php
/**
 * N24 §1: milestone date estimation and ordering.
 * Verifies:
 *  - ipob_estimate_dates: T+1 allotment, T+2 refund/credit, T+3 listing (business days)
 *  - NSE holidays are skipped
 *  - credit_date never post-dates listing_date
 *  - ipob_dates_valid: rejects out-of-order chains
 *  - ipob_milestone_timeline: omits steps that would violate ordering
 *
 *     php tests/test_n16_dates.php
 */
error_reporting( E_ALL );
$GLOBALS['r'] = array( 'pass' => 0, 'fail' => 0 );

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );

// ---- WordPress stubs ----
function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function wp_date( $f, $ts = null ) { return date( $f, $ts ?? time() ); }
function apply_filters( $t, $v ) { return $v; }
function do_action() {}
function add_action() {}
function add_filter() {}

$themeDir = dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409';

/**
 * Extract one function definition from functions.php via string search.
 * Same mechanism as test_part3_lists.php.
 */
function extract_fn( $filename, $funcname ) {
	$src = file_get_contents( $filename );
	$pos = strpos( $src, 'function ' . $funcname . '(' );
	if ( false === $pos ) return '';
	$start = $pos;
	$sig_start = strpos( $src, '(', $pos );
	$brace_pos = strpos( $src, '{', $sig_start );
	if ( false === $brace_pos ) return '';
	$depth = 1;
	$i = $brace_pos + 1;
	$len = strlen( $src );
	while ( $i < $len && $depth > 0 ) {
		$ch = $src[$i];
		if ( '{' === $ch ) $depth++;
		if ( '}' === $ch ) $depth--;
		$i++;
	}
	return substr( $src, $start, $i - $start );
}

$src = $themeDir . '/functions.php';

// Extract target functions
$extracted = 0;
foreach ( array( 'ipob_estimate_dates', 'ipob_dates_valid', 'ipob_nse_bse_holidays_2026', 'ipob_short_date' ) as $fn ) {
	$code = extract_fn( $src, $fn );
	if ( $code !== '' && ! function_exists( $fn ) ) {
		eval( $code );
		$extracted++;
	}
}

// ipob_milestone_timeline depends on ipob_dates_valid and ipob_short_date
$timeline_code = extract_fn( $src, 'ipob_milestone_timeline' );
if ( $timeline_code !== '' && ! function_exists( 'ipob_milestone_timeline' ) ) {
	eval( $timeline_code );
	$extracted++;
}

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['r']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['r']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

check( 'extracted all 5 target functions', $extracted === 5, "got $extracted" );

// ---- Core4: close 27 Oct 2026 (Tue) ----
// Holidays near this range: Oct 20 (Dussehra) — before close, no effect.
// T+1 = Wed 28 Oct, T+2 = Thu 29 Oct, T+3 = Fri 30 Oct.
$core4 = array(
	'name'       => 'Core4 Engineers',
	'open_date'  => '2026-10-22', // Tue (but actually should be Wed 23 Oct per ORDER; using test fixture)
	'close_date' => '2026-10-27', // Wed
);

$estimated = ipob_estimate_dates( $core4 );

check( 'allotment_date filled (T+1 = 28 Oct)', $estimated['allotment_date'] === '2026-10-28', $estimated['allotment_date'] ?? 'null' );
check( 'refund_date filled (T+2 = 29 Oct)', $estimated['refund_date'] === '2026-10-29', $estimated['refund_date'] ?? 'null' );
check( 'credit_date filled (T+2 = 29 Oct)', $estimated['credit_date'] === '2026-10-29', $estimated['credit_date'] ?? 'null' );
check( 'listing_date filled (T+3 = 30 Oct)', $estimated['listing_date'] === '2026-10-30', $estimated['listing_date'] ?? 'null' );
check( 'credit_date <= listing_date', $estimated['credit_date'] <= $estimated['listing_date'] );

// ---- Holiday skip: close 26 Oct 2026 (Mon) ----
// Holidays: Oct 20 (Tue) — before close. No holiday between Oct 26 and Oct 30.
// T+1 = Tue 27 Oct, T+2 = Wed 28 Oct, T+3 = Thu 29 Oct.
$hol = array( 'name' => 'HolCo', 'close_date' => '2026-10-26' );
$est2 = ipob_estimate_dates( $hol );
check( 'holiday close: allotment = 27 Oct', $est2['allotment_date'] === '2026-10-27', $est2['allotment_date'] ?? 'null' );
check( 'holiday close: listing = 29 Oct', $est2['listing_date'] === '2026-10-29', $est2['listing_date'] ?? 'null' );

// ---- Holiday in the middle of the T+ window ----
// Close = 16 Oct 2026 (Fri). Holidays: Oct 20 (Tue, Dussehra).
// T+1 = Mon 19 Oct (skip Sat 17, Sun 18)
// T+2 = Wed 21 Oct (skip Tue 20 = holiday)
// T+3 = Thu 22 Oct
$holidays_in_window = array( 'name' => 'HolCo2', 'close_date' => '2026-10-16' );
$est3 = ipob_estimate_dates( $holidays_in_window );
check( 'holiday in window: allotment = 19 Oct', $est3['allotment_date'] === '2026-10-19', $est3['allotment_date'] ?? 'null' );
check( 'holiday in window: refund = 21 Oct (skips Sat,Sun,holiday)', $est3['refund_date'] === '2026-10-21', $est3['refund_date'] ?? 'null' );
check( 'holiday in window: listing = 22 Oct', $est3['listing_date'] === '2026-10-22', $est3['listing_date'] ?? 'null' );

// ---- Existing dates are never overwritten ----
$has_dates = array(
	'name'          => 'HasDatesCo',
	'close_date'    => '2026-10-27',
	'allotment_date' => '2026-10-29',
	'listing_date'   => '2026-10-30',
);
$est4 = ipob_estimate_dates( $has_dates );
check( 'existing allotment_date preserved', $est4['allotment_date'] === '2026-10-29', $est4['allotment_date'] ?? 'null' );
check( 'existing listing_date preserved', $est4['listing_date'] === '2026-10-30' );
check( 'missing refund estimated from close', $est4['refund_date'] === '2026-10-29');

// ---- ipob_dates_valid ----
check( 'valid chain passes', ipob_dates_valid( array(
	'open_date' => '2026-10-22', 'close_date' => '2026-10-27',
	'allotment_date' => '2026-10-28', 'refund_date' => '2026-10-29',
	'credit_date' => '2026-10-29', 'listing_date' => '2026-10-30',
)) === true );

check( 'credit > listing fails', ipob_dates_valid( array(
	'close_date' => '2026-10-27',
	'refund_date' => '2026-10-29', 'credit_date' => '2026-11-02',
	'listing_date' => '2026-10-30',
)) === false );

check( 'open > close fails', ipob_dates_valid( array(
	'open_date' => '2026-10-28', 'close_date' => '2026-10-27',
)) === false );

check( 'empty close passes (nothing to validate)', ipob_dates_valid( array() ) === true );

// ---- ipob_milestone_timeline: skips out-of-order steps ----
$bad_row = array(
	'open_date' => '2026-10-22', 'close_date' => '2026-10-27',
	'allotment_date' => '2026-10-28', 'refund_date' => '2026-10-29',
	'credit_date' => '2026-11-02', 'listing_date' => '2026-10-30', // credit > listing
);
$html = ipob_milestone_timeline( $bad_row );
// "2 Nov" is the credit date that violates ordering — it must NOT appear
check( 'timeline omits out-of-order credit date', false === strpos( $html, '2 Nov' ) );
// Bidding opens (22 Oct) through listing (30 Oct) should still appear
check( 'timeline keeps valid earlier steps', false !== strpos( $html, 'Bidding opens' ) );
check( 'timeline keeps listing step', false !== strpos( $html, 'Listing' ) );

// ---- ipob_milestone_timeline: valid chain shows all steps ----
$good_row = ipob_estimate_dates( array(
	'open_date' => '2026-10-22', 'close_date' => '2026-10-27',
) );
$html2 = ipob_milestone_timeline( $good_row );
check( 'valid timeline shows allotment', false !== strpos( $html2, 'Allotment' ) );
check( 'valid timeline shows credit', false !== strpos( $html2, 'Credit to demat' ) );
check( 'valid timeline shows listing', false !== strpos( $html2, 'Listing' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
printf( "N16 date tests: %d passed, %d failed\n", $GLOBALS['r']['pass'], $GLOBALS['r']['fail'] );
exit( $GLOBALS['r']['fail'] ? 1 : 0 );
