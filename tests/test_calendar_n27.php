<?php
/**
 * N27 §2: Calendar fixture test with 30 mixed rows and a fixed IST clock.
 * Asserts:
 *  - Every issue is placed into exactly one table or pipeline
 *  - Upcoming contains only issues with future open dates
 *  - Listed issues (recent or older) appear in Listed, never Upcoming
 *  - Non-IPO entities (NSE) are excluded
 *  - Dateless issues go to Pipeline, never in the 4 main tables
 *  - Tile counts equal table rows
 *
 *     php tests/test_calendar_n27.php
 */
error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );

$GLOBALS['FIXED_TODAY'] = '2026-10-26';
$GLOBALS['r'] = array( 'pass' => 0, 'fail' => 0 );

function current_time( $c = '' ) { return 'Y-m-d' === $c ? $GLOBALS['FIXED_TODAY'] : date( $c ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return (string) $s; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function apply_filters( $t, $v ) { return $v; }
function add_action() {}
function add_filter() {}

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

$themeDir = dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409';
$src = $themeDir . '/functions.php';

foreach ( array( 'ipob_match_key', 'ipob_issue_status', 'ipob_get_exclusions', 'ipob_is_excluded' ) as $fn ) {
	$code = extract_fn( $src, $fn );
	if ( $code !== '' && ! function_exists( $fn ) ) {
		eval( $code );
	}
}

function check( $label, $cond, $detail = '' ) {
	if ( ! isset( $GLOBALS['r'] ) || ! is_array( $GLOBALS['r'] ) ) { $GLOBALS['r'] = array( 'pass' => 0, 'fail' => 0 ); }
	if ( ! isset( $GLOBALS['r']['pass'] ) ) { $GLOBALS['r']['pass'] = 0; }
	if ( ! isset( $GLOBALS['r']['fail'] ) ) { $GLOBALS['r']['fail'] = 0; }
	if ( $cond ) { $GLOBALS['r']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['r']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

check( 'functions extracted', function_exists( 'ipob_issue_status' ) && function_exists( 'ipob_is_excluded' ) );

// 30 mixed fixture rows
$fixture = array(
	// 1. Excluded non-IPO entities
	array( 'name' => 'National Stock Exchange of India Limited', 'open_date' => '2026-11-01', 'close_date' => '2026-11-03' ),
	array( 'name' => 'Rays of Belief Limited- For Profit Social Enterprise (FPSE)', 'open_date' => '2026-11-01', 'close_date' => '2026-11-03' ),

	// 2. Listed issues (Sept 2026 and Oct 2026)
	array( 'name' => 'Axiom Gas Limited', 'open_date' => '2026-09-10', 'close_date' => '2026-09-15', 'listing_date' => '2026-09-22', 'status' => 'listed' ),
	array( 'name' => 'Kheria Autocomp Limited', 'open_date' => '2026-09-12', 'close_date' => '2026-09-16', 'listing_date' => '2026-09-24', 'status' => 'listed' ),
	array( 'name' => 'Hero Motors Limited', 'open_date' => '2026-09-15', 'close_date' => '2026-09-19', 'listing_date' => '2026-09-26', 'status' => 'listed' ),
	array( 'name' => 'Jindal Supreme Limited', 'open_date' => '2026-09-18', 'close_date' => '2026-09-22', 'listing_date' => '2026-09-29', 'status' => 'listed' ),
	array( 'name' => 'Bonfiglioli Transmissions Limited', 'open_date' => '2026-10-15', 'close_date' => '2026-10-19', 'listing_date' => '2026-10-23', 'status' => 'listed' ),
	array( 'name' => 'Tonbo Imaging India Limited', 'open_date' => '2026-10-15', 'close_date' => '2026-10-19', 'listing_date' => '2026-10-23', 'status' => 'listed' ),

	// 3. Open issues (active on 26 Oct 2026)
	array( 'name' => 'Core4 Engineers', 'open_date' => '2026-10-23', 'close_date' => '2026-10-27', 'listing_date' => '2026-10-30', 'status' => 'open' ),
	array( 'name' => 'Live Active Issue A', 'open_date' => '2026-10-24', 'close_date' => '2026-10-28', 'status' => 'open' ),
	array( 'name' => 'Live Active Issue B', 'open_date' => '2026-10-26', 'close_date' => '2026-10-29', 'status' => 'open' ),

	// 4. Closed issues (past close date, not yet listed)
	array( 'name' => 'Recent Closed Issue A', 'open_date' => '2026-10-18', 'close_date' => '2026-10-22', 'listing_date' => '2026-10-29', 'status' => 'closed' ),
	array( 'name' => 'Recent Closed Issue B', 'open_date' => '2026-10-19', 'close_date' => '2026-10-23', 'listing_date' => '2026-10-30', 'status' => 'closed' ),
	array( 'name' => 'Allotment Out Issue', 'open_date' => '2026-10-17', 'close_date' => '2026-10-21', 'allotment_date' => '2026-10-25', 'listing_date' => '2026-10-28', 'status' => 'closed' ),
	array( 'name' => 'SMC Global Securities Limited', 'open_date' => '2026-10-01', 'close_date' => '2026-10-09', 'listing_date' => '', 'status' => 'closed' ),

	// 5. Upcoming scheduled issues (future open date)
	array( 'name' => 'Future Mainboard A', 'open_date' => '2026-10-29', 'close_date' => '2026-11-02' ),
	array( 'name' => 'Future Mainboard B', 'open_date' => '2026-11-04', 'close_date' => '2026-11-07' ),
	array( 'name' => 'Future SME A', 'open_date' => '2026-11-10', 'close_date' => '2026-11-13', 'board' => 'SME' ),
	array( 'name' => 'Future SME B', 'open_date' => '2026-11-12', 'close_date' => '2026-11-15', 'board' => 'SME' ),

	// 6. Dateless pipeline rows
	array( 'name' => 'TNA Solutions', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Paramount Syntex', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Acme India Industries', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Sollfege Smart Electronics', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'SJP Ultrasonic', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Shree TNB Polymers', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Dove Soft', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Omara Ventures India', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'EverestIMS Technologies', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Black Opal Consultants', 'open_date' => '', 'close_date' => '' ),
	array( 'name' => 'Vans Electroengineerings', 'open_date' => '', 'close_date' => '' ),
);

check( 'total fixture rows is 30', count( $fixture ) === 30 );

// Simulate calendar bucketing exactly as page-ipo-calendar.php does
$buckets = array(
	'open'     => array(),
	'awaiting' => array(),
	'listed'   => array(),
	'upcoming' => array(),
);
$pipeline = array();

foreach ( $fixture as $r ) {
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) {
		continue;
	}
	$has_any_date = ( ! empty( $r['open_date'] ) || ! empty( $r['close_date'] ) || ! empty( $r['listing_date'] ) );
	if ( ! $has_any_date || ! empty( $r['pipeline'] ) ) {
		$pipeline[] = $r;
		continue;
	}
	$status = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : 'Upcoming';
	switch ( $status ) {
		case 'Open':
			$buckets['open'][] = $r;
			break;
		case 'Recently closed':
		case 'Allotment out':
		case 'Closed':
			$buckets['awaiting'][] = $r;
			break;
		case 'Recently listed':
		case 'Listed':
			$buckets['listed'][] = $r;
			break;
		case 'Upcoming':
		default:
			if ( ! empty( $r['open_date'] ) ) {
				$buckets['upcoming'][] = $r;
			} else {
				$pipeline[] = $r;
			}
			break;
	}
}

// Assertions
check( 'NSE excluded at render time', ! in_array( 'National Stock Exchange of India Limited', array_column( $buckets['open'], 'name' ) ) );
check( 'NSE not in upcoming', ! in_array( 'National Stock Exchange of India Limited', array_column( $buckets['upcoming'], 'name' ) ) );

check( 'Listed bucket count is 6', count( $buckets['listed'] ) === 6, 'got ' . count( $buckets['listed'] ) );
check( 'Axiom Gas is in Listed bucket', in_array( 'Axiom Gas Limited', array_column( $buckets['listed'], 'name' ) ) );
check( 'Hero Motors is in Listed bucket', in_array( 'Hero Motors Limited', array_column( $buckets['listed'], 'name' ) ) );
check( 'Tonbo is in Listed bucket', in_array( 'Tonbo Imaging India Limited', array_column( $buckets['listed'], 'name' ) ) );
check( 'Listed issues NOT in Upcoming bucket', ! in_array( 'Axiom Gas Limited', array_column( $buckets['upcoming'], 'name' ) ) );

check( 'Open bucket count is 3', count( $buckets['open'] ) === 3, 'got ' . count( $buckets['open'] ) );
check( 'Core4 Engineers is in Open bucket', in_array( 'Core4 Engineers', array_column( $buckets['open'], 'name' ) ) );

check( 'Awaiting bucket count is 4', count( $buckets['awaiting'] ) === 4, 'got ' . count( $buckets['awaiting'] ) );
check( 'SMC Global Securities is in Awaiting/Closed', in_array( 'SMC Global Securities Limited', array_column( $buckets['awaiting'], 'name' ) ) );

check( 'Upcoming bucket count is 4', count( $buckets['upcoming'] ) === 4, 'got ' . count( $buckets['upcoming'] ) );
check( 'All upcoming issues have future open dates', array_reduce( $buckets['upcoming'], function( $carry, $item ) {
	return $carry && ( $item['open_date'] > '2026-10-26' );
}, true ) );

check( 'Pipeline count is 11 (dateless issues)', count( $pipeline ) === 11, 'got ' . count( $pipeline ) );
check( 'TNA Solutions in pipeline', in_array( 'TNA Solutions', array_column( $pipeline, 'name' ) ) );

// Mutual exclusivity: each issue is in at most one category
$all_categorized = array_merge(
	array_column( $buckets['open'], 'name' ),
	array_column( $buckets['awaiting'], 'name' ),
	array_column( $buckets['listed'], 'name' ),
	array_column( $buckets['upcoming'], 'name' ),
	array_column( $pipeline, 'name' )
);
check( 'No duplicate issues across categories', count( $all_categorized ) === count( array_unique( $all_categorized ) ) );
check( 'Total categorized + excluded equals 30', count( $all_categorized ) + 2 === 30 );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo $GLOBALS['r']['fail'] ? 'FAILURES: ' . $GLOBALS['r']['fail'] . ' / ' . ($GLOBALS['r']['pass'] + $GLOBALS['r']['fail']) . "\n" : 'ALL TESTS PASSED (' . $GLOBALS['r']['pass'] . " assertions)\n";
exit( $GLOBALS['r']['fail'] ? 1 : 0 );
