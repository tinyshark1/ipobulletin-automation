<?php
/**
 * N24 §2: /recently-closed-ipos/ and /listed-ipos/ template tests.
 * Verifies:
 *  - The recently-closed template shows rows whose close_date < today and listing_date >= today (or empty)
 *  - The empty case shows "No recently closed IPOs right now."
 *  - The listed template shows rows with past listing dates
 *  - The empty case shows "No recently listed IPOs right now."
 *
 * The templates are included with mock functions; their output is captured and asserted.
 *
 *     php tests/test_n17_pages.php
 */
error_reporting( E_ALL );
$GLOBALS['r'] = array( 'pass' => 0, 'fail' => 0 );
$GLOBALS['MOCK_ROWS'] = array();

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'DAY_IN_SECONDS', 86400 );
$GLOBALS['FIXED_TODAY'] = '2026-10-24';

// ---- fixed-clock WordPress stubs ----
function current_time( $c = '' ) { return 'Y-m-d' === $c ? $GLOBALS['FIXED_TODAY'] : date( $c ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return (string) $s; }
function esc_url_raw( $s ) { return (string) $s; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function apply_filters( $t, $v ) { return $v; }
function add_action() {} function add_filter() {} function do_action() {}
function get_option( $k, $d = false ) { return $d; }
function update_option() { return true; }
function is_wp_error() { return false; }
function wp_kses_post( $s ) { return $s; }
function wpautop( $s ) { return $s; }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function wp_strip_all_tags( $s ) { return strip_tags((string)$s); }
function wp_json_encode( $v ) { return json_encode( $v ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function get_header() {}
function get_footer() {}
function get_post_field( $k, $id ) { return ''; }
function get_the_ID() { return 0; }
function number_format_i18n( $n, $d = 0 ) { return number_format( (float) $n, $d ); }

// ---- Mock ipob_all_issues: returns global mock rows ----
function ipob_all_issues() {
	return (array) ( $GLOBALS['MOCK_ROWS'] ?? array() );
}

// ---- Mock fallback: pass-through in tests ----
function ipob_fallback_closed_listed( $issues ) {
	return $issues;
}

// ---- ipob_hub_url stub ----
function ipob_hub_url( $name, $slug = '' ) {
	return 'https://ipobulletin.com/ipo/' . ( $slug ?: sanitize_title( $name ) ) . '/';
}

// ---- Extract real theme functions from functions.php ----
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

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['r']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['r']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

$themeDir = dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409';

// ---- Stub helpers used by templates ----
function ipob_match_key( $n ) {
	$s = strtolower( (string) $n );
	$s = preg_replace( '/\\b(limited|ltd|ipo|private|pvt|the|sme)\\b/', ' ', $s );
	return trim( preg_replace( '/[^a-z0-9]+/', ' ', $s ) );
}
function ipob_short_date( $iso ) {
	$ts = strtotime( (string) $iso );
	return $ts ? date( 'j M Y', $ts ) : '';
}
function ipob_format_subscription( $v ) {
	return number_format( (float) $v, 2 ) . 'x';
}
function ipob_gmp_hub_text( $gmp ) {
	$v = trim( (string) $gmp );
	$low = preg_replace( '/^gmp\s*/i', '', strtolower( $v ) );
	if ( '' === $low || '0' === $low || '—' === $low || 'n/a' === $low || 'tba' === $low ) {
		return 'No quote yet';
	}
	return '₹' . $v;
}

// Extract remaining theme functions that are NOT stubbed above
$extracted = 0;
foreach ( array(
	'ipob_issue_status', 'ipob_status_label', 'ipob_hub_link_html',
	'ipob_editor_intro',
) as $fn ) {
	$code = extract_fn( $themeDir . '/functions.php', $fn );
	if ( $code !== '' && ! function_exists( $fn ) ) {
		eval( $code );
		$extracted++;
	}
}
check( 'extracted theme functions', $extracted === 4, "got $extracted" );

// ---- Fixture: today = 2026-10-24 ----
// Core4: closed 22 Oct (2 days ago), no allotment yet (so ipob_issue_status = Recently closed),
// listing 30 Oct (in future). ListedCo: closed 15 Oct, listing 19 Oct (5 days ago) -> Listed
$GLOBALS['MOCK_ROWS'] = array(
	array(
		'name' => 'Core4 Engineers', 'slug' => 'core4-engineers-ipo', 'board' => 'mainboard',
		'status' => 'closed', 'status_label' => 'Recently closed',
		'open_date' => '2026-10-20', 'close_date' => '2026-10-22',
		'listing_date' => '2026-10-30',
		'price_band' => '88-93', 'issue_size' => 'Rs 111.6 Cr', 'lot_size' => 1200,
		'gmp' => 18, 'subscription' => 3.42,
		'hub_url' => 'https://ipobulletin.com/ipo/core4-engineers/',
	),
	array(
		'name' => 'ListedCo', 'slug' => 'listed-co-ipo', 'board' => 'mainboard',
		'status' => 'listed', 'status_label' => 'Listed',
		'open_date' => '2026-10-10', 'close_date' => '2026-10-15',
		'listing_date' => '2026-10-19',
		'price_band' => '120-125', 'lot_size' => 400,
		'gmp' => 12, 'subscription' => 2.5,
		'issue_price' => 123, 'listing_price' => 130, 'gain_pct' => 5.7,
		'hub_url' => 'https://ipobulletin.com/ipo/listed-co/',
	),
);

// ---- Test recently-closed template ----
ob_start();
include $themeDir . '/page-recently-closed-ipos.php';
$rc_html = ob_get_clean();

check( 'recently-closed: Core4 appears in table', false !== strpos( $rc_html, 'Core4 Engineers' ) );
check( 'recently-closed: ListedCo does NOT appear (already listed)', false === strpos( $rc_html, 'ListedCo' ) );
check( 'recently-closed: count line correct', false !== strpos( $rc_html, '1 issue' ) );
check( 'recently-closed: empty message NOT shown when rows exist', false === strpos( $rc_html, 'No recently closed IPOs right now' ) );

// ---- Test recently-closed with empty data ----
$GLOBALS['MOCK_ROWS'] = array();
ob_start();
include $themeDir . '/page-recently-closed-ipos.php';
$rc_empty = ob_get_clean();

check( 'recently-closed: empty shows message', false !== strpos( $rc_empty, 'No recently closed IPOs right now' ) );
check( 'recently-closed: empty shows no table', false === strpos( $rc_empty, '<table' ) );

// ---- Test listed template ----
$GLOBALS['MOCK_ROWS'] = array(
	array(
		'name' => 'ListedCo', 'slug' => 'listed-co-ipo', 'board' => 'mainboard',
		'status' => 'listed', 'status_label' => 'Listed',
		'close_date' => '2026-10-15', 'listing_date' => '2026-10-19',
		'issue_price' => 123, 'listing_price' => 130, 'gain_pct' => 5.7,
		'hub_url' => 'https://ipobulletin.com/ipo/listed-co/',
	),
);
ob_start();
include $themeDir . '/page-listed-ipos.php';
$li_html = ob_get_clean();

check( 'listed: ListedCo appears in table', false !== strpos( $li_html, 'ListedCo' ) );
check( 'listed: empty state NOT shown when rows exist', false === strpos( $li_html, 'No recently listed IPOs' ) );

// ---- Test listed template with empty data ----
$GLOBALS['MOCK_ROWS'] = array();
ob_start();
include $themeDir . '/page-listed-ipos.php';
$li_empty = ob_get_clean();

check( 'listed: empty shows one-line message', false !== strpos( $li_empty, 'No recently listed IPOs right now.' ) );
check( 'listed: empty shows no data rows', false === strpos( $li_empty, '<strong>' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
printf( "N17 page tests: %d passed, %d failed\n", $GLOBALS['r']['pass'], $GLOBALS['r']['fail'] );
exit( $GLOBALS['r']['fail'] ? 1 : 0 );
