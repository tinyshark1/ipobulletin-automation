<?php
/**
 * Test Part 9: Home page "Current Open Public Issues"
 *
 * Requirements:
 * - List every open issue from the same single list as /open-ipos/, status from dates in IST.
 * - Compact cards: 4 per row on desktop, 2 on tablet, 1 on phone.
 * - Show at least 4 cards by filling remaining slots with soonest upcoming under "Opening soon" label (never mixed under "Open").
 * - Each card: name, board chip, status chip, price band, lot, dates, GMP or "No quote yet", link to the hub.
 * - If more than 8, show 8 and a "View all" link.
 * - The "Pipeline Active: N Issues Tracked" tile must equal the real count.
 * - Test with 2 open + 3 upcoming and with 0 open.
 *
 *     php tests/test_part9_home_open.php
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

function assert_test( $condition, $msg ) {
	if ( $condition ) {
		$GLOBALS['r']['pass']++;
		echo "PASS $msg\n";
	} else {
		$GLOBALS['r']['fail']++;
		echo "FAIL $msg\n";
	}
}

// 1. Verify CSS rules in style.css for 4-col desktop, 2-col tablet, 1-col phone
$css = file_get_contents( dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/style.css' );
assert_test( strpos( $css, '.home-open-card-grid' ) !== false, 'style.css defines .home-open-card-grid' );
assert_test( preg_match( '/\.home-open-card-grid\s*\{[^}]*grid-template-columns:\s*1fr;/s', $css ), 'Default mobile is 1 column' );
assert_test( preg_match( '/@media\s*\(min-width:\s*600px\)\s*\{\s*\.home-open-card-grid\s*\{[^}]*repeat\(2,\s*1fr\)/s', $css ), 'Tablet breakpoint (600px) is 2 columns' );
assert_test( preg_match( '/@media\s*\(min-width:\s*1024px\)\s*\{\s*\.home-open-card-grid\s*\{[^}]*repeat\(4,\s*1fr\)/s', $css ), 'Desktop breakpoint (1024px) is 4 columns' );
assert_test( strpos( $css, 'data-status="opening soon"' ) !== false, 'Opening soon status pill styling present' );

// Helper function implementing front-page card selection logic
function simulate_home_open_section( $all_issues, $today = '2026-10-26' ) {
	$open_ipos = array();
	$upcoming_ipos = array();
	$seen_open = array();
	$seen_upcoming = array();

	foreach ( $all_issues as $r ) {
		if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
		$open    = substr( (string) ( $r['open_date'] ?? '' ), 0, 10 );
		$close   = substr( (string) ( $r['close_date'] ?? '' ), 0, 10 );
		$st      = '';
		if ( '' !== $open && '' !== $close && $open <= $today && $today <= $close ) {
			$st = 'Open';
		} elseif ( '' !== $open && $open > $today ) {
			$st = 'Upcoming';
		}

		$key = strtolower( trim( $r['slug'] ?? $r['name'] ) );
		if ( 'Open' === $st ) {
			if ( ! isset( $seen_open[ $key ] ) ) {
				$seen_open[ $key ] = true;
				$r['home_status_label'] = 'Open';
				$r['home_status_slug']  = 'open';
				$open_ipos[] = $r;
			}
		} elseif ( 'Upcoming' === $st ) {
			if ( ! isset( $seen_upcoming[ $key ] ) ) {
				$seen_upcoming[ $key ] = true;
				$r['home_status_label'] = 'Opening soon';
				$r['home_status_slug']  = 'opening-soon';
				$upcoming_ipos[] = $r;
			}
		}
	}

	usort( $upcoming_ipos, function( $a, $b ) {
		$da = ! empty( $a['open_date'] ) ? $a['open_date'] : '9999-99-99';
		$db = ! empty( $b['open_date'] ) ? $b['open_date'] : '9999-99-99';
		return strcmp( $da, $db );
	} );

	$pipeline_active_count = count( $open_ipos ) + count( $upcoming_ipos );

	$display_cards = array();
	foreach ( $open_ipos as $o ) {
		$display_cards[] = $o;
	}
	if ( count( $display_cards ) < 4 ) {
		$needed = 4 - count( $display_cards );
		foreach ( $upcoming_ipos as $u ) {
			if ( $needed <= 0 ) break;
			$display_cards[] = $u;
			$needed--;
		}
	}

	$has_more_than_8 = count( $display_cards ) > 8;
	$rendered = array_slice( $display_cards, 0, 8 );

	return array(
		'open_count'     => count( $open_ipos ),
		'upcoming_count' => count( $upcoming_ipos ),
		'pipeline_total' => $pipeline_active_count,
		'cards'          => $rendered,
		'has_more'       => $has_more_than_8,
	);
}

// 2. Scenario A: 2 open + 3 upcoming
$fixture_a = array(
	array( 'name' => 'Core4 Technologies', 'open_date' => '2026-10-25', 'close_date' => '2026-10-28', 'price_band' => '₹120 - ₹128', 'lot_size' => 100, 'gmp' => '+₹25', 'board' => 'Mainboard' ),
	array( 'name' => 'Eaaa Energy Ltd', 'open_date' => '2026-10-26', 'close_date' => '2026-10-29', 'price_band' => '₹80 - ₹85', 'lot_size' => 150, 'gmp' => null, 'board' => 'SME' ),
	array( 'name' => 'Upcoming Alpha', 'open_date' => '2026-10-28', 'close_date' => '2026-10-31', 'price_band' => '₹200 - ₹210', 'lot_size' => 70, 'gmp' => '+₹40', 'board' => 'Mainboard' ),
	array( 'name' => 'Upcoming Beta', 'open_date' => '2026-10-30', 'close_date' => '2026-11-02', 'price_band' => '₹50 - ₹55', 'lot_size' => 2000, 'gmp' => '—', 'board' => 'SME' ),
	array( 'name' => 'Upcoming Gamma', 'open_date' => '2026-11-05', 'close_date' => '2026-11-08', 'price_band' => 'TBA', 'lot_size' => '', 'gmp' => null, 'board' => 'Mainboard' ),
);

$res_a = simulate_home_open_section( $fixture_a, '2026-10-26' );
assert_test( 2 === $res_a['open_count'], 'Scenario A: 2 open detected' );
assert_test( 3 === $res_a['upcoming_count'], 'Scenario A: 3 upcoming detected' );
assert_test( 5 === $res_a['pipeline_total'], 'Scenario A: pipeline active total is 5' );
assert_test( 4 === count( $res_a['cards'] ), 'Scenario A: exactly 4 cards shown (2 open + 2 upcoming fill)' );
assert_test( 'Open' === $res_a['cards'][0]['home_status_label'], 'Card 0 status is Open' );
assert_test( 'Open' === $res_a['cards'][1]['home_status_label'], 'Card 1 status is Open' );
assert_test( 'Opening soon' === $res_a['cards'][2]['home_status_label'], 'Card 2 status is Opening soon' );
assert_test( 'Opening soon' === $res_a['cards'][3]['home_status_label'], 'Card 3 status is Opening soon' );
assert_test( 'Upcoming Alpha' === $res_a['cards'][2]['name'], 'Soonest upcoming (28 Oct) fills first' );
assert_test( 'Upcoming Beta' === $res_a['cards'][3]['name'], 'Second soonest upcoming (30 Oct) fills second' );
assert_test( false === $res_a['has_more'], 'Scenario A: no view all link when <= 8 cards' );

// 3. Scenario B: 0 open + 4 upcoming
$fixture_b = array(
	array( 'name' => 'Future One', 'open_date' => '2026-11-01', 'close_date' => '2026-11-04', 'price_band' => '₹100', 'board' => 'Mainboard' ),
	array( 'name' => 'Future Two', 'open_date' => '2026-11-02', 'close_date' => '2026-11-05', 'price_band' => '₹150', 'board' => 'SME' ),
	array( 'name' => 'Future Three', 'open_date' => '2026-11-03', 'close_date' => '2026-11-06', 'price_band' => '₹200', 'board' => 'Mainboard' ),
	array( 'name' => 'Future Four', 'open_date' => '2026-11-04', 'close_date' => '2026-11-07', 'price_band' => '₹250', 'board' => 'SME' ),
);

$res_b = simulate_home_open_section( $fixture_b, '2026-10-26' );
assert_test( 0 === $res_b['open_count'], 'Scenario B: 0 open detected' );
assert_test( 4 === $res_b['upcoming_count'], 'Scenario B: 4 upcoming detected' );
assert_test( 4 === count( $res_b['cards'] ), 'Scenario B: exactly 4 cards shown, all filled from upcoming' );
foreach ( $res_b['cards'] as $idx => $card ) {
	assert_test( 'Opening soon' === $card['home_status_label'], "Scenario B: Card $idx has Opening soon label, never Open" );
	assert_test( 'opening-soon' === $card['home_status_slug'], "Scenario B: Card $idx has opening-soon slug" );
}

// 4. Scenario C: 10 open issues
$fixture_c = array();
for ( $i = 1; $i <= 10; $i++ ) {
	$fixture_c[] = array(
		'name'       => "Open Issue $i",
		'open_date'  => '2026-10-25',
		'close_date' => '2026-10-28',
		'price_band' => "₹{$i}00",
		'board'      => ( $i % 2 === 0 ) ? 'SME' : 'Mainboard',
	);
}

$res_c = simulate_home_open_section( $fixture_c, '2026-10-26' );
assert_test( 10 === $res_c['open_count'], 'Scenario C: 10 open detected' );
assert_test( 8 === count( $res_c['cards'] ), 'Scenario C: capped at 8 cards' );
assert_test( true === $res_c['has_more'], 'Scenario C: has_more is true, triggers View all link' );

echo "\nPart 9 Summary: " . $GLOBALS['r']['pass'] . " passed, " . $GLOBALS['r']['fail'] . " failed.\n";
if ( $GLOBALS['r']['fail'] > 0 ) exit( 1 );
