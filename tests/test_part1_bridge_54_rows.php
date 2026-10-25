<?php
/**
 * Test Part 1: Bridge 54-row payload storage and rejection of silent truncation.
 *
 * Verifies:
 * 1. Stores a 54-row payload through ipob_data_validate() and update_option()
 * 2. Reads back all 54 rows without any data loss
 * 3. Rejects (does NOT silently truncate) malformed rows (non-array row)
 * 4. Rejects rows with empty names and provides the exact error message
 * 5. Rejects oversized payloads (> 512 KB) with byte size in the error response
 *
 * Run: php tests/test_part1_bridge_54_rows.php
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

// WordPress mock environment
if ( ! function_exists( 'sanitize_text_field' ) ) {
	function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
}
if ( ! function_exists( 'sanitize_title' ) ) {
	function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
}
if ( ! function_exists( 'wp_json_encode' ) ) {
	function wp_json_encode( $data ) { return json_encode( $data ); }
}
if ( ! function_exists( 'add_action' ) ) { function add_action() {} }
if ( ! function_exists( 'add_filter' ) ) { function add_filter() {} }
if ( ! function_exists( 'apply_filters' ) ) { function apply_filters( $tag, $value ) { return $value; } }
if ( ! function_exists( 'register_deactivation_hook' ) ) { function register_deactivation_hook() {} }
if ( ! function_exists( 'wp_date' ) ) { function wp_date( $f, $ts = null, $tz = null ) { return date( $f, $ts ?? time() ); } }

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

require_once dirname( __DIR__ ) . '/wp-plugin/ipob-data/ipob-data.php';

echo "--- 1. Testing 54-row payload store and read back ---\n";
$payload_54 = array(
	'source_note'  => 'api',
	'generated_at' => gmdate( 'c' ),
	'ipos'         => array(),
	'gmp'          => array(),
);

for ( $i = 1; $i <= 54; $i++ ) {
	$payload_54['ipos'][] = array(
		'name'           => "Test Enterprise {$i} Limited",
		'slug'           => "test-enterprise-{$i}-limited-ipo",
		'board'          => ( $i % 3 === 0 ) ? 'SME' : 'Mainboard',
		'status'         => ( $i <= 5 ) ? 'open' : ( ( $i <= 20 ) ? 'upcoming' : 'closed' ),
		'price_band'     => "{$i}00-{$i}50",
		'issue_size'     => "{$i}50 Cr",
		'lot_size'       => 100 * $i,
		'open_date'      => '2026-10-20',
		'close_date'     => '2026-10-24',
		'allotment_date' => '2026-10-27',
		'listing_date'   => '2026-10-30',
		'gmp'            => (float) ( $i * 10 ),
		'gmp_percent'    => 15.5,
		'source'         => 'api',
	);
}

for ( $i = 1; $i <= 35; $i++ ) {
	$payload_54['gmp'][] = array(
		'name'        => "Test Enterprise {$i} Limited",
		'slug'        => "test-enterprise-{$i}-limited-ipo",
		'gmp'         => (float) ( $i * 10 ),
		'gmp_percent' => 15.5,
		'source'      => 'api',
	);
}

list( $ok, $err, $clean ) = ipob_data_validate( $payload_54 );
check( 'ipob_data_validate accepts 54-row payload', $ok === true, $err );
check( 'clean ipos row count is exactly 54', count( $clean['ipos'] ) === 54 );
check( 'clean gmp row count is exactly 35', count( $clean['gmp'] ) === 35 );

// Store in bridge option
$clean['updated_at'] = gmdate( 'c' );
update_option( IPOB_DATA_OPTION, $clean, false );

// Read back from bridge
$stored = ipob_data_get();
check( 'ipob_data_get returns non-empty store', ! empty( $stored['data'] ) );
check( 'read-back ipos contains all 54 rows', count( $stored['data']['ipos'] ) === 54 );
check( 'first row name matches', $stored['data']['ipos'][0]['name'] === 'Test Enterprise 1 Limited' );
check( '54th row name matches', $stored['data']['ipos'][53]['name'] === 'Test Enterprise 54 Limited' );
check( 'read-back gmp contains all 35 rows', count( $stored['data']['gmp'] ) === 35 );

echo "\n--- 2. Testing rejection of malformed and empty rows (NO silent truncation) ---\n";
// Non-array row in ipos
$bad_payload_1 = array(
	'ipos' => array(
		array( 'name' => 'Valid Company Ltd' ),
		'malformed string row',
	),
	'gmp' => array(
		array( 'name' => 'Valid Company Ltd' ),
	),
);
list( $ok1, $err1, $clean1 ) = ipob_data_validate( $bad_payload_1 );
check( 'Rejects non-array row instead of silent drop', $ok1 === false );
check( 'Error specifies row index and type requirement', strpos( $err1, 'ipos row at index 1 must be an object' ) !== false, $err1 );

// Empty name row in ipos
$bad_payload_2 = array(
	'ipos' => array(
		array( 'name' => 'Valid Company Ltd' ),
		array( 'name' => '' ),
	),
	'gmp' => array(
		array( 'name' => 'Valid Company Ltd' ),
	),
);
list( $ok2, $err2, $clean2 ) = ipob_data_validate( $bad_payload_2 );
check( 'Rejects empty name row instead of silent drop', $ok2 === false );
check( 'Error specifies row index and empty name reason', strpos( $err2, 'ipos row at index 1 has empty name' ) !== false, $err2 );

// Non-array row in gmp
$bad_payload_3 = array(
	'ipos' => array(
		array( 'name' => 'Valid Company Ltd' ),
	),
	'gmp' => array(
		12345,
	),
);
list( $ok3, $err3, $clean3 ) = ipob_data_validate( $bad_payload_3 );
check( 'Rejects non-array gmp row instead of silent drop', $ok3 === false );
check( 'Error specifies gmp index and type requirement', strpos( $err3, 'gmp row at index 0 must be an object' ) !== false, $err3 );

echo "\n--- 3. Testing oversized payload rejection ---\n";
$huge_payload = array(
	'ipos' => array(),
	'gmp'  => array( array( 'name' => 'Huge Corp' ) ),
);
// Generate ~600 KB payload
for ( $i = 0; $i < 3000; $i++ ) {
	$huge_payload['ipos'][] = array(
		'name'        => "Huge Corp {$i} Limited with excessive metadata padding " . str_repeat( 'X', 200 ),
		'description' => str_repeat( 'Z', 100 ),
	);
}
list( $ok_huge, $err_huge, $clean_huge ) = ipob_data_validate( $huge_payload );
check( 'Rejects payload over 512 KB', $ok_huge === false );
check( 'Error reports byte size limit and received bytes', strpos( $err_huge, 'payload larger than 524288 bytes (received' ) !== false, $err_huge );

echo "\n============================================================\n";
echo "Part 1 Bridge Tests: {$GLOBALS['pass']} passed, {$GLOBALS['fail']} failed\n";
echo "============================================================\n";
exit( $GLOBALS['fail'] > 0 ? 1 : 0 );
