<?php
/**
 * CONTINUE parts 2/3/4 tests: counters from one status function, the lot-cost table, the GMP history, the
 * recently-closed page and the menu.
 *
 *     php tests/test_continue_parts.php
 */
error_reporting( E_ALL );
$GLOBALS['c'] = array( 'pass' => 0, 'fail' => 0, 'options' => array() );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['c']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['c']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

define( 'ABSPATH', __DIR__ );
function get_option( $k, $d = false ) { return $GLOBALS['c']['options'][ $k ] ?? $d; }
function update_option( $k, $v, $auto = null ) { $GLOBALS['c']['options'][ $k ] = $v; return true; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_url( $s ) { return (string) $s; }
function number_format_i18n( $n ) { return number_format( (float) $n ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function add_action() {} function add_filter() {} function apply_filters( $t, $v ) { return $v; }
function is_admin() { return false; } function get_the_ID() { return 0; } function get_post_meta() { return ''; }
function get_the_terms() { return array(); } function is_wp_error() { return false; }
function wp_date( $f, $t = null ) { return date( $f, $t ?? time() ); }
function get_term_link( $t ) { return 'https://ipobulletin.com/ipo/x/'; }
function post_type_exists() { return false; } function taxonomy_exists( $t ) { return 'ipob_ipo' === $t; }
if ( ! function_exists( 'current_time' ) ) { function current_time( $t, $gmt = 0 ) { return $t === 'Y-m-d' ? date( 'Y-m-d' ) : ( $t === 'timestamp' ? time() : date( 'Y-m-d H:i:s' ) ); } }

$src = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php' );
foreach ( array( 'ipob_field_filled', 'ipob_merge_fields', 'ipob_issue_status', 'ipob_status_label', 'ipob_lot_costs', 'ipob_gmp_history', 'ipob_gmp_sparkline', 'ipob_count', 'ipob_filter_open', 'ipob_is_open_now' ) as $fn ) {
	$start = strpos( $src, 'function ' . $fn . '(' );
	if ( false === $start ) { echo "MISSING $fn\n"; continue; }
	$brace = strpos( $src, '{', $start );
	$depth = 0;
	for ( $i = $brace, $len = strlen( $src ); $i < $len; $i++ ) {
		if ( '{' === $src[ $i ] ) { $depth++; } elseif ( '}' === $src[ $i ] ) { $depth--; if ( 0 === $depth ) { break; } }
	}
	eval( substr( $src, $start, $i - $start + 1 ) );
}

// ---- Part 2: counters agree with rows, at a fixed date
$today = gmdate( 'Y-m-d' );
$rows  = array(
	array( 'name' => 'Core4 Engineers Limited', 'open_date' => gmdate( 'Y-m-d', time() - 86400 ), 'close_date' => gmdate( 'Y-m-d', time() + 2 * 86400 ) ),
	array( 'name' => 'Ajwa Projects', 'open_date' => gmdate( 'Y-m-d', time() + 3 * 86400 ) ),
	array( 'name' => 'Old Issue', 'close_date' => gmdate( 'Y-m-d', time() - 5 * 86400 ) ),
	array( 'name' => '', 'open_date' => $today ),
);
$open  = ipob_filter_open( $rows );
check( 'the open counter equals the open rows', 1 === ipob_count( $open ), (string) ipob_count( $open ) );
check( 'an upcoming issue is not counted as open', 0 === ipob_count( ipob_filter_open( array( $rows[1] ) ) ) );
check( 'the count helper ignores nameless rows', 1 === ipob_count( array( array( 'name' => 'A' ), array( 'name' => '' ) ) ) );
check( 'a closed issue inside 30 days is Recently closed', 'Recently closed' === ipob_issue_status( $rows[2] ) );
check( 'Core4 inside its window is Open', 'Open' === ipob_issue_status( $rows[0] ) );

// ---- Part 3: what will it cost me
$costs = ipob_lot_costs( 1200, '88-93' );
check( 'three applications are computed', 3 === count( $costs ), (string) count( $costs ) );
check( 'one retail lot = 1,200 shares = Rs 1,11,600', 111600 === (int) $costs[0]['amount'], (string) $costs[0]['amount'] );
check( 'S-HNI is at least Rs 2 lakh', $costs[1]['amount'] >= 200000, (string) $costs[1]['amount'] );
check( 'B-HNI is at least Rs 10 lakh', $costs[2]['amount'] >= 1000000, (string) $costs[2]['amount'] );
check( 'no price band means no table', array() === ipob_lot_costs( 1200, '' ) );

// ---- Part 3: GMP history + sparkline
$GLOBALS['c']['options']['ipob_gmp_history'] = array( 'core4-engineers' => array(
	array( 'date' => gmdate( 'Y-m-d', time() - 3 * 86400 ), 'gmp' => '12' ),
	array( 'date' => gmdate( 'Y-m-d', time() - 2 * 86400 ), 'gmp' => '15' ),
	array( 'date' => gmdate( 'Y-m-d', time() - 86400 ), 'gmp' => '18' ),
) );
$hist = ipob_gmp_history( 'core4-engineers-ipo' );
check( 'the history is read by normalised slug', 3 === count( $hist ), (string) count( $hist ) );
check( 'the sparkline renders as inline SVG', false !== strpos( ipob_gmp_sparkline( $hist ), '<svg' ) );
check( 'one point is not a chart', '' === ipob_gmp_sparkline( array( array( 'gmp' => '5' ) ) ) );

// ---- Part 4: the page and the menu
$theme = __DIR__ . '/../wp-theme/ipobulletin-v4-409/';
$page  = file_get_contents( $theme . 'page-recently-closed-ipos.php' );
check( 'the recently-closed page exists and filters by the one status function', false !== strpos( $page, "=== ipob_issue_status" ) );
check( 'every row links to its hub', false !== strpos( $page, 'ipob_hub_link_html' ) );
check( 'the page shows one "as of" time', false !== strpos( $page, 'data as of' ) );
check( 'the page never prints a bare dash', false === strpos( $page, '>—<' ) );
check( 'the header menu lists Recently closed', false !== strpos( file_get_contents( $theme . 'header.php' ), '/recently-closed-ipos/' ) );
check( 'the page installs itself once', false !== strpos( file_get_contents( $theme . 'functions.php' ), 'ipob_pages_version' ) );
check( 'the hub has the cost table', false !== strpos( file_get_contents( $theme . 'taxonomy-ipob_ipo.php' ), 'What will it cost me?' ) );
check( 'the hub has the GMP history block', false !== strpos( file_get_contents( $theme . 'taxonomy-ipob_ipo.php' ), 'gmp-history' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['c']['fail'] ? 'FAILURES: ' . $GLOBALS['c']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['c']['pass'] . " assertions)\n";
exit( $GLOBALS['c']['fail'] ? 1 : 0 );
