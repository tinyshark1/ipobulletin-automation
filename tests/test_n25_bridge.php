<?php
/**
 * N25 Bridge & Provenance unit tests.
 *
 * Verifies:
 *  - ipob_data_public_row accepts source, sources_n, gmp_updated
 *  - ipob_data_validate accepts top-level track_record, source_note, generated_at
 *  - ipob_data_validate rejects non-scalars / oversized payloads
 *  - staleness rule evaluates generated_at correctly
 *  - ipob_gmp_provenance_label formatting
 *  - ipob_gmp_display formatting ("No quote yet" never "₹0")
 *
 * Run:
 *  php tests/test_n25_bridge.php
 */
error_reporting( E_ALL );
$GLOBALS['pass'] = 0;
$GLOBALS['fail'] = 0;

function check( $desc, $ok, $msg = '' ) {
	if ( $ok ) {
		$GLOBALS['pass']++;
		echo 'PASS ' . $desc . "\n";
	} else {
		$GLOBALS['fail']++;
		echo 'FAIL ' . $desc . ( $msg ? ' [' . $msg . ']' : '' ) . "\n";
	}
}

define( 'ABSPATH', __DIR__ );
const HOUR_IN_SECONDS = 3600;

// WordPress stubs
if ( ! function_exists( 'sanitize_text_field' ) ) {
	function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
}
if ( ! function_exists( 'sanitize_title' ) ) {
	function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
}
if ( ! function_exists( 'wp_json_encode' ) ) {
	function wp_json_encode( $data ) { return json_encode( $data ); }
}
if ( ! function_exists( 'add_action' ) ) {
	function add_action() {}
}
if ( ! function_exists( 'add_filter' ) ) {
	function add_filter() {}
}
if ( ! function_exists( 'apply_filters' ) ) {
	function apply_filters( $tag, $value ) { return $value; }
}
if ( ! function_exists( 'register_deactivation_hook' ) ) {
	function register_deactivation_hook() {}
}
if ( ! function_exists( 'wp_date' ) ) {
	function wp_date( $f, $ts = null, $tz = null ) { return date( $f, $ts ?? time() ); }
}

$mock_options = array();
function get_option( $key, $default = false ) {
	global $mock_options;
	return array_key_exists( $key, $mock_options ) ? $mock_options[ $key ] : $default;
}
function update_option( $key, $val, $autoload = null ) {
	global $mock_options;
	$mock_options[ $key ] = $val;
	return true;
}

// Load plugin code
require_once dirname( __DIR__ ) . '/wp-plugin/ipob-data/ipob-data.php';

// Extract provenance functions from theme functions.php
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

$theme_functions = dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/functions.php';
foreach ( array( 'ipob_format_gmp_time', 'ipob_gmp_provenance_label', 'ipob_gmp_display' ) as $fn ) {
	$code = extract_fn( $theme_functions, $fn );
	if ( $code && ! function_exists( $fn ) ) {
		eval( $code );
	}
}

// -------------------------------------------------------------------------
// 1. ipob_data_public_row: new fields
// -------------------------------------------------------------------------
$raw_row = array(
	'name'        => 'Acme Tech Limited',
	'slug'        => 'acme-tech',
	'gmp'         => 120.5,
	'gmp_percent' => 24.1,
	'gmp_updated' => '2026-10-25T16:00:00+00:00',
	'sources_n'   => 3,
	'source'      => 'api',
);

$pub = ipob_data_public_row( $raw_row );
check( 'public row carries source', 'api' === $pub['source'] );
check( 'public row carries sources_n as integer', 3 === $pub['sources_n'] );
check( 'public row carries gmp_updated string', '2026-10-25T16:00:00+00:00' === $pub['gmp_updated'] );
check( 'public row keeps float gmp', 120.5 === $pub['gmp'] );

// -------------------------------------------------------------------------
// 2. ipob_data_validate: new top-level fields
// -------------------------------------------------------------------------
$payload = array(
	'source_note'  => 'api',
	'generated_at' => '2026-10-25T16:12:48+00:00',
	'track_record' => array(
		'ipos_measured'   => 24,
		'within_5_pct'    => 41.7,
		'within_10_pct'   => 66.7,
		'within_10_count' => 16,
	),
	'gmp' => array(
		$raw_row,
	),
	'ipos' => array(),
);

list( $ok, $err, $clean ) = ipob_data_validate( $payload );
check( 'valid payload with track_record accepted', true === $ok, $err );
check( 'clean payload contains source_note', 'api' === $clean['source_note'] );
check( 'clean payload contains generated_at', '2026-10-25T16:12:48+00:00' === $clean['generated_at'] );
check( 'clean payload contains track_record', 24 === $clean['track_record']['ipos_measured'] );
check( 'clean payload track_record within_10_pct', 66.7 === $clean['track_record']['within_10_pct'] );
check( 'clean payload track_record within_10_count', 16 === $clean['track_record']['within_10_count'] );

// -------------------------------------------------------------------------
// 3. Reject invalid payloads
// -------------------------------------------------------------------------
list( $bad_ok, $bad_err ) = ipob_data_validate( 'not an array' );
check( 'non-array payload rejected', false === $bad_ok );

list( $empty_ok, $empty_err ) = ipob_data_validate( array( 'gmp' => array(), 'ipos' => array() ) );
check( 'empty gmp and ipos rejected to prevent wiping', false === $empty_ok );

// -------------------------------------------------------------------------
// 4. Staleness rule
// -------------------------------------------------------------------------
// A. Fresh payload (< 6 hours old)
$mock_options[ IPOB_DATA_OPTION ] = array(
	'generated_at' => gmdate( 'c', time() - 2 * HOUR_IN_SECONDS ), // 2 hours old
	'updated_at'   => gmdate( 'c', time() - 2 * HOUR_IN_SECONDS ),
	'source_note'  => 'api',
	'track_record' => array( 'ipos_measured' => 24 ),
	'gmp'          => array(),
	'ipos'         => array(),
);
$store_fresh = ipob_data_get();
check( 'fresh payload is not stale', false === $store_fresh['stale'] );
check( 'store exposes source_note', 'api' === $store_fresh['source_note'] );
check( 'store exposes track_record', 24 === $store_fresh['track_record']['ipos_measured'] );

// B. Stale payload (> 6 hours old)
$mock_options[ IPOB_DATA_OPTION ] = array(
	'generated_at' => gmdate( 'c', time() - 7 * HOUR_IN_SECONDS ), // 7 hours old
	'updated_at'   => gmdate( 'c', time() - 1 * HOUR_IN_SECONDS ),
	'source_note'  => 'api',
	'track_record' => array(),
	'gmp'          => array(),
	'ipos'         => array(),
);
$store_stale = ipob_data_get();
check( 'generated_at older than 6h is stale', true === $store_stale['stale'] );

// -------------------------------------------------------------------------
// 5. Theme provenance & display helpers
// -------------------------------------------------------------------------
$prov_label = ipob_gmp_provenance_label( 2, '2026-10-25T16:00:00+00:00' );
check( 'provenance label contains Unofficial GMP', false !== strpos( $prov_label, 'Unofficial GMP' ) );
check( 'provenance label contains 2 sources', false !== strpos( $prov_label, '2 sources' ) );
check( 'provenance label contains updated', false !== strpos( $prov_label, 'updated' ) );

$single_source = ipob_gmp_provenance_label( 1, '' );
check( 'single source formatted as 1 source', 'Unofficial GMP, 1 source' === $single_source );

// GMP display: never "₹0", shows "No quote yet"
check( 'null gmp returns "No quote yet"', 'No quote yet' === ipob_gmp_display( null ) );
check( 'empty string gmp returns "No quote yet"', 'No quote yet' === ipob_gmp_display( '' ) );
check( 'zero gmp returns "No quote yet"', 'No quote yet' === ipob_gmp_display( 0 ) );
check( 'zero float gmp returns "No quote yet"', 'No quote yet' === ipob_gmp_display( 0.0 ) );
check( 'dash gmp returns "No quote yet"', 'No quote yet' === ipob_gmp_display( '—' ) );
check( 'valid gmp returns currency prefixed', '₹250' === ipob_gmp_display( 250 ) );
check( 'valid string gmp with currency untouched', '₹250' === ipob_gmp_display( '₹250' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['fail'] ? 'FAILURES: ' . $GLOBALS['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['pass'] . " assertions)\n";
exit( $GLOBALS['fail'] ? 1 : 0 );
