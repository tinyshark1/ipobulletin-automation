<?php
/**
 * Test Part 10: Stale and wrong text on /upcoming-ipos/ and /ipo-calendar/
 *
 * Requirements:
 * - One list for all pages.
 * - "No IPOs have an active bidding window today (date)" may appear only when open list is empty and date is render date in IST.
 * - Counters equal rows across All / Mainboard / SME.
 * - Listed issues (National Stock Exchange, SMC Global, Zetwerk, Sahajanand Medical) never appear in Upcoming.
 * - Page cache: bridge store calls purge hook (litespeed_purge_all / litespeed_purge_url), and Cache-Control is 10 minutes (600s).
 *
 *     php tests/test_part10_cache_stale.php
 */

error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );

$GLOBALS['FIXED_TODAY'] = '2026-10-26';
$GLOBALS['results_test'] = array( 'pass' => 0, 'fail' => 0 );
$GLOBALS['purged_hooks'] = array();

function current_time( $c = '' ) { return 'Y-m-d' === $c ? $GLOBALS['FIXED_TODAY'] : date( $c ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return (string) $s; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function apply_filters( $t, $v ) { return $v; }
function add_action() {}
function add_filter() {}
function date_i18n( $fmt ) { return date( $fmt, strtotime( $GLOBALS['FIXED_TODAY'] ) ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }

function do_action( $tag, ...$args ) {
	$GLOBALS['purged_hooks'][] = array( 'tag' => $tag, 'args' => $args );
}

function assert_test( $condition, $msg ) {
	if ( $condition ) {
		$GLOBALS['results_test']['pass']++;
		echo "PASS $msg\n";
	} else {
		$GLOBALS['results_test']['fail']++;
		echo "FAIL $msg\n";
	}
}

// 1. Verify Cache-Control header has max-age=600 (10 minutes)
$func_src = file_get_contents( dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/functions.php' );
assert_test( strpos( $func_src, 'max-age=600' ) !== false, 'functions.php sets Cache-Control max-age=600 (10 minutes)' );

// 2. Extract ipob_is_known_listed, ipob_issue_status, ipob_is_excluded
function extract_fn( $src, $funcname ) {
	$pos = strpos( $src, 'function ' . $funcname . '(' );
	if ( false === $pos ) return '';
	$brace_pos = strpos( $src, '{', $pos );
	if ( false === $brace_pos ) return '';
	$depth = 1;
	$i = $brace_pos + 1;
	$len = strlen( $src );
	while ( $i < $len && $depth > 0 ) {
		$c = $src[ $i ];
		if ( '{' === $c ) $depth++;
		elseif ( '}' === $c ) $depth--;
		$i++;
	}
	return substr( $src, $pos, $i - $pos );
}

eval( extract_fn( $func_src, 'ipob_match_key' ) );
eval( extract_fn( $func_src, 'ipob_get_exclusions' ) );
eval( extract_fn( $func_src, 'ipob_is_excluded' ) );
eval( extract_fn( $func_src, 'ipob_is_known_listed' ) );
eval( extract_fn( $func_src, 'ipob_issue_status' ) );
eval( extract_fn( $func_src, 'ipob_editor_intro' ) );

// 3. Test that Listed entities never return 'Upcoming'
$listed_candidates = array(
	'National Stock Exchange of India Limited',
	'National Stock Exchange of India',
	'SMC Global Securities Limited',
	'SMC Global',
	'Zetwerk',
	'Zetwerk Manufacturing Businesses Limited',
	'Sahajanand Medical Technologies Limited',
	'Sahajanand Medical',
);

foreach ( $listed_candidates as $cand ) {
	$is_ex = ipob_is_excluded( $cand );
	$is_listed = ipob_is_known_listed( $cand );
	$row = array( 'name' => $cand, 'open_date' => '', 'close_date' => '', 'status' => '' );
	$st = ipob_issue_status( $row );

	if ( false !== strpos( strtolower( $cand ), 'national stock' ) ) {
		assert_test( true === $is_ex, "$cand is excluded by render-time exclusions" );
	} else {
		assert_test( true === $is_listed, "$cand is identified as known listed" );
		assert_test( 'Listed' === $st || 'Recently listed' === $st, "$cand status is Listed (got $st), NEVER Upcoming" );
	}
}

// 4. Test board counters and upcoming separation logic
$fixture = array(
	// Excluded or listed: should be filtered out
	array( 'name' => 'National Stock Exchange of India', 'board' => 'Mainboard', 'open_date' => '2026-11-01' ),
	array( 'name' => 'SMC Global Securities Limited', 'board' => 'Mainboard', 'open_date' => '' ),
	array( 'name' => 'Zetwerk Manufacturing', 'board' => 'Mainboard', 'open_date' => '' ),
	array( 'name' => 'Sahajanand Medical Technologies', 'board' => 'Mainboard', 'open_date' => '' ),

	// Scheduled upcoming: strictly future open date
	array( 'name' => 'Upcoming Mainboard Alpha', 'board' => 'Mainboard', 'open_date' => '2026-10-29', 'close_date' => '2026-11-02' ),
	array( 'name' => 'Upcoming Mainboard Beta', 'board' => 'Mainboard', 'open_date' => '2026-11-04', 'close_date' => '2026-11-07' ),
	array( 'name' => 'Upcoming SME One', 'board' => 'SME', 'open_date' => '2026-11-10', 'close_date' => '2026-11-13' ),
	array( 'name' => 'Upcoming SME Two', 'board' => 'SME', 'open_date' => '2026-11-12', 'close_date' => '2026-11-15' ),
	array( 'name' => 'Upcoming SME Three', 'board' => 'SME', 'open_date' => '2026-11-15', 'close_date' => '2026-11-18' ),

	// Pipeline dateless
	array( 'name' => 'Draft DRHP Only', 'board' => 'Mainboard', 'open_date' => '', 'close_date' => '' ),
);

$today = '2026-10-26';
$scheduled = array();
$pipeline  = array();

foreach ( $fixture as $r ) {
	if ( ipob_is_excluded( $r['name'] ) ) continue;
	if ( ipob_is_known_listed( $r['name'] ) ) continue;
	$st = ipob_issue_status( $r );
	if ( in_array( $st, array( 'Listed', 'Recently listed', 'Open', 'Closed', 'Recently closed' ), true ) ) continue;

	$open = substr( (string) ( $r['open_date'] ?? '' ), 0, 10 );
	if ( ! empty( $open ) && $open > $today && empty( $r['pipeline'] ) ) {
		$scheduled[] = $r;
	} else {
		$pipeline[] = $r;
	}
}

$count_all = count( $scheduled );
$count_mainboard = count( array_filter( $scheduled, function( $u ) { return 'mainboard' === strtolower( $u['board'] ?? 'mainboard' ); } ) );
$count_sme = count( array_filter( $scheduled, function( $u ) { return 'sme' === strtolower( $u['board'] ?? '' ); } ) );

assert_test( 5 === $count_all, "Total scheduled upcoming rows = 5 (got $count_all)" );
assert_test( 2 === $count_mainboard, "Mainboard upcoming rows = 2 (got $count_mainboard)" );
assert_test( 3 === $count_sme, "SME upcoming rows = 3 (got $count_sme)" );
assert_test( 1 === count( $pipeline ), "Pipeline dateless rows = 1 (got " . count( $pipeline ) . ")" );

// 5. Test ipob_editor_intro strips stale text
$stale_sample = '<p>Currently open 0 Issues</p><p>No IPOs have an active bidding window today (25 Oct 2026)</p><p>Valid intro prose about upcoming offerings.</p>';
$cleaned = ipob_editor_intro( $stale_sample );
assert_test( strpos( $cleaned, 'Currently open 0 Issues' ) === false, 'ipob_editor_intro strips Currently open 0 Issues' );
assert_test( strpos( $cleaned, 'active bidding window' ) === false, 'ipob_editor_intro strips active bidding window note' );
assert_test( strpos( $cleaned, 'Valid intro prose' ) !== false, 'ipob_editor_intro preserves legitimate editor prose' );

// 6. Test bridge store purge action hook in ipob-data
$plugin_src = file_get_contents( dirname( __DIR__ ) . '/wp-plugin/ipob-data/ipob-data.php' );
assert_test( strpos( $plugin_src, "do_action( 'ipob_data_pushed'" ) !== false, 'ipob-data calls ipob_data_pushed hook' );
assert_test( strpos( $plugin_src, "do_action( 'litespeed_purge_all' )" ) !== false, 'ipob-data calls litespeed_purge_all' );
assert_test( strpos( $plugin_src, "do_action( 'litespeed_purge_url'" ) !== false, 'ipob-data calls litespeed_purge_url' );
assert_test( strpos( $plugin_src, "'/upcoming-ipos/'" ) !== false, 'ipob-data purges /upcoming-ipos/' );
assert_test( strpos( $plugin_src, "'/ipo-calendar/'" ) !== false, 'ipob-data purges /ipo-calendar/' );

echo "\nPart 10 Summary: " . $GLOBALS['results_test']['pass'] . " passed, " . $GLOBALS['results_test']['fail'] . " failed.\n";
if ( $GLOBALS['results_test']['fail'] > 0 ) exit( 1 );
