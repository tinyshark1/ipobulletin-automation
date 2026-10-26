<?php
/**
 * R2/Z1/Z2 tests: one list drives every table, editor tables are stripped, open and recently-closed are non-empty
 * for fixtures that match the live symptoms.
 *
 *     php tests/test_final_seo.php
 */
error_reporting( E_ALL );
$GLOBALS['z'] = array( 'pass' => 0, 'fail' => 0, 'options' => array() );

function check( $l, $c, $d = '' ) { if ( $c ) { $GLOBALS['z']['pass']++; echo "PASS $l\n"; } else { $GLOBALS['z']['fail']++; echo "FAIL $l $d\n"; } }

define( 'ABSPATH', __DIR__ );
function get_option( $k, $d = false ) { return $GLOBALS['z']['options'][ $k ] ?? $d; }
function update_option( $k, $v, $a = null ) { $GLOBALS['z']['options'][ $k ] = $v; return true; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_url( $s ) { return (string) $s; }
function esc_attr( $s ) { return esc_html( $s ); }
function number_format_i18n( $n ) { return number_format( (float) $n ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function add_action() {} function add_filter() {} function apply_filters( $t, $v ) { return $v; }
function is_wp_error() { return false; } function get_term_link( $t ) { return 'https://ipobulletin.com/ipo/x/'; }
function post_type_exists() { return false; } function taxonomy_exists( $t ) { return 'ipob_ipo' === $t; }
function get_page_by_path() { return null; }
if ( ! function_exists( 'current_time' ) ) { function current_time( $t, $gmt = 0 ) { return $t === 'Y-m-d' ? date( 'Y-m-d' ) : ( $t === 'timestamp' ? time() : date( 'Y-m-d H:i:s' ) ); } }
function get_post_field() { return ''; } function get_the_ID() { return 0; } function get_post_meta() { return ''; }
function get_the_terms() { return array(); }
function wp_date( $f, $t = null ) { return date( $f, $t ?? time() ); }

class IPOB_Data {
	public static function get_merged_snapshot() {
		return array(
			array( 'name' => 'Core4 Engineers Limited', 'slug' => 'core4-engineers', 'board' => 'mainboard',
				'open_date' => gmdate( 'Y-m-d', time() - 86400 ), 'close_date' => gmdate( 'Y-m-d', time() + 2 * 86400 ),
				'lot_size' => 1200, 'price_band' => '88-93', 'gmp' => '18', 'gmp_updated' => '24 Oct, 12:00 PM' ),
			array( 'name' => 'Old Issue Ltd', 'close_date' => gmdate( 'Y-m-d', time() - 5 * 86400 ) ),
		);
	}
}
function ipob_ipoguru_rows() { return array( 'rows' => array() ); }

$src = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php' );
foreach ( array( 'ipob_field_filled', 'ipob_merge_fields', 'ipob_issue_status', 'ipob_status_label', 'ipob_all_issues', 'ipob_editor_intro', 'ipob_match_key', 'ipob_hub_url', 'ipob_count', 'ipob_filter_open', 'ipob_is_open_now', 'ipob_short_date' ) as $fn ) {
	$start = strpos( $src, 'function ' . $fn . '(' );
	if ( false === $start ) { echo "MISSING $fn\n"; continue; }
	$brace = strpos( $src, '{', $start );
	$depth = 0;
	for ( $i = $brace, $len = strlen( $src ); $i < $len; $i++ ) {
		if ( '{' === $src[ $i ] ) { $depth++; } elseif ( '}' === $src[ $i ] ) { $depth--; if ( 0 === $depth ) { break; } }
	}
	eval( substr( $src, $start, $i - $start + 1 ) );
}

// ---- Z1: /open-ipos/ must not say 0 when Core4 is open
$all = ipob_all_issues();
$open = array_values( array_filter( $all, function ( $r ) { return 'Open' === ipob_issue_status( $r ); } ) );
check( 'ipob_all_issues returns the snapshot plus nothing when the bridge is empty', count( $all ) >= 2, (string) count( $all ) );
check( 'Core4 inside its window is Open (Z1)', 1 === count( $open ), (string) count( $open ) );
check( 'the open count is not zero', 1 === ipob_count( $open ) );

// ---- Z2: recently-closed is non-empty for an issue closed 5 days ago
$closed = array_values( array_filter( $all, function ( $r ) { return 'Recently closed' === ipob_issue_status( $r ); } ) );
check( 'a 5-day-old close is Recently closed (Z2)', 1 === count( $closed ), (string) count( $closed ) );

// ---- R2: editor tables are stripped so a stale table can never be echoed
$html = '<p>Intro sentence.</p><table><tr><th>Opening Soon</th></tr><tr><td>Core4</td></tr></table><div>Opening Soon placeholder</div><p>After.</p>';
$intro = ipob_editor_intro( $html );
check( 'a <table> is stripped from the editor intro', false === strpos( $intro, '<table' ) );
check( 'the Opening Soon block is stripped', false === stripos( $intro, 'Opening Soon' ) );
check( 'plain prose survives', false !== strpos( $intro, 'Intro sentence' ) && false !== strpos( $intro, 'After.' ) );

// ---- the templates no longer call the_content for their tables
foreach ( array( 'page-open-ipos.php', 'page-upcoming-ipos.php', 'page-recently-closed-ipos.php' ) as $tpl ) {
	$t = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/' . $tpl );
	check( "$tpl renders its rows from ipob_all_issues()", false !== strpos( $t, 'ipob_all_issues' ) );
	check( "$tpl never echoes a raw the_content() table", false !== strpos( $t, 'ipob_editor_intro' ) || false === strpos( $t, 'the_content' ) );
}
check( 'every name in the rows is linked through the one helper', false !== strpos( file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/page-recently-closed-ipos.php' ), 'ipob_hub_link_html' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['z']['fail'] ? 'FAILURES: ' . $GLOBALS['z']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['z']['pass'] . " assertions)\n";
exit( $GLOBALS['z']['fail'] ? 1 : 0 );
