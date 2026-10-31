<?php
/**
 * Test: Ticker negative cache (120 s) and 3-second request budget cap.
 *
 * Requirements:
 * (1) Short negative cache: when Yahoo fetch fails for all symbols, store a transient (120 s)
 *     so subsequent page loads do not retry on every load.
 * (2) Cap total time spent fetching quotes per request at ~3 seconds (shorter per-call timeout <= 1.5s,
 *     stop when budget is used, fall back to stored last close or "Data updating").
 *
 * Run:
 *     php tests/test_ticker_negative_cache.php
 */

error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'MINUTE_IN_SECONDS', 60 );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'DAY_IN_SECONDS', 86400 );
define( 'WEEK_IN_SECONDS', 604800 );

$GLOBALS['transients']    = array();
$GLOBALS['transient_ttl'] = array();
$GLOBALS['options']       = array();
$GLOBALS['http_calls']    = array();
$GLOBALS['mock_mode']     = 'fail'; // 'fail', 'slow', 'success'

function get_transient( $k ) {
	return $GLOBALS['transients'][ $k ] ?? false;
}

function set_transient( $k, $v, $exp ) {
	$GLOBALS['transients'][ $k ]    = $v;
	$GLOBALS['transient_ttl'][ $k ] = $exp;
	return true;
}

function delete_transient( $k ) {
	unset( $GLOBALS['transients'][ $k ], $GLOBALS['transient_ttl'][ $k ] );
	return true;
}

function get_option( $k, $def = false ) {
	return $GLOBALS['options'][ $k ] ?? $def;
}

function update_option( $k, $v, $autoload = null ) {
	$GLOBALS['options'][ $k ] = $v;
	return true;
}

function current_time( $t ) {
	return time();
}

function is_wp_error( $r ) {
	return is_array( $r ) && ! empty( $r['error'] );
}

function wp_remote_retrieve_response_code( $r ) {
	return $r['code'] ?? 200;
}

function wp_remote_retrieve_body( $r ) {
	return $r['body'] ?? '';
}

function ipob_ist_format( $ts_or_iso, $fmt = 'j M Y, H:i' ) {
	if ( ! $ts_or_iso ) return '';
	try {
		$dt = is_numeric( $ts_or_iso )
			? ( new DateTimeImmutable( '@' . (int) $ts_or_iso ) )->setTimezone( new DateTimeZone( 'Asia/Kolkata' ) )
			: new DateTimeImmutable( (string) $ts_or_iso, new DateTimeZone( 'Asia/Kolkata' ) );
		return $dt->format( $fmt );
	} catch ( Exception $e ) {
		return (string) $ts_or_iso;
	}
}

function wp_remote_get( $url, $args = array() ) {
	$GLOBALS['http_calls'][] = array( 'url' => $url, 'args' => $args );

	if ( 'fail' === $GLOBALS['mock_mode'] ) {
		return array( 'code' => 500, 'body' => '', 'error' => true );
	}

	if ( 'timeout_sim' === $GLOBALS['mock_mode'] ) {
		// Simulate network delay consuming time budget
		usleep( 500000 ); // 0.5s delay
		return array( 'code' => 504, 'body' => '', 'error' => true );
	}

	return array( 'code' => 404, 'body' => '' );
}

require_once dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/inc/live-indices.php';

$passed = 0;
$failed = 0;

function assert_test( $cond, $msg ) {
	global $passed, $failed;
	if ( $cond ) {
		$passed++;
		echo "PASS $msg\n";
	} else {
		$failed++;
		echo "FAIL $msg\n";
	}
}

echo "--- TEST 1: Negative Cache (120 s) on Complete Fetch Failure ---\n";
// Clear state
$GLOBALS['transients'] = array();
$GLOBALS['transient_ttl'] = array();
$GLOBALS['http_calls'] = array();
$GLOBALS['mock_mode'] = 'fail';

// Seed a known stored last close
$known_close = array(
	'NIFTY 50'    => array( 'value' => 23053.10, 'change_pct' => 0.51, 'time' => 1793354471, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'NSE via Yahoo Finance' ),
	'SENSEX'      => array( 'value' => 74459.53, 'change_pct' => 0.42, 'time' => 1793354550, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'BSE via Yahoo Finance' ),
	'_updated_at_ist' => '30 Oct 2026, 15:30 IST',
	'_cached_at'      => 1793354471,
);
update_option( 'ipob_ticker_indices_last_close', $known_close );

// Run 1: All fetches fail -> should set 120s negative cache transient and return fallback
$res1 = ipob_get_ticker_indices();

assert_test( isset( $GLOBALS['transients']['ipob_ticker_negative_cache'] ), 'Negative cache transient ipob_ticker_negative_cache is set' );
assert_test( $GLOBALS['transient_ttl']['ipob_ticker_negative_cache'] === 120, 'Negative cache transient TTL is exactly 120 seconds' );
assert_test( isset( $res1['NIFTY 50']['value'] ) && 23053.10 === (float) $res1['NIFTY 50']['value'], 'Fallback to stored last close succeeds' );
$initial_call_count = count( $GLOBALS['http_calls'] );
assert_test( $initial_call_count > 0, "HTTP attempts made during first call ($initial_call_count calls)" );

// Run 2: Second call within 120s must hit negative cache with ZERO additional HTTP calls
$res2 = ipob_get_ticker_indices();
$second_call_count = count( $GLOBALS['http_calls'] );
assert_test( $second_call_count === $initial_call_count, 'Second call within 120s makes ZERO additional HTTP requests (hits negative cache)' );
assert_test( $res2 === $res1, 'Second call returns identical cached fallback payload' );

echo "\n--- TEST 2: Per-Call Timeout & 3-Second Total Time Budget Cap ---\n";
// Clear cache to trigger fresh fetch
delete_transient( 'ipob_ticker_indices' );
delete_transient( 'ipob_ticker_negative_cache' );
delete_transient( 'ipob_ticker_indices_fail' );
$GLOBALS['http_calls'] = array();
$GLOBALS['mock_mode'] = 'timeout_sim';

$t_start = microtime( true );
$res3 = ipob_get_ticker_indices();
$t_elapsed = microtime( true ) - $t_start;

// Check per-call timeout parameter
$per_call_timeouts = array_map( function( $c ) { return $c['args']['timeout'] ?? null; }, $GLOBALS['http_calls'] );
$all_short_timeouts = true;
foreach ( $per_call_timeouts as $tout ) {
	if ( $tout === null || $tout > 2.0 ) {
		$all_short_timeouts = false;
	}
}
assert_test( $all_short_timeouts, 'Per-call timeouts are capped (<= 2.0s, typically 1.5s or remaining budget)' );
assert_test( $t_elapsed <= 3.8, sprintf( 'Total fetch elapsed time is capped near 3s (took %.2fs)', $t_elapsed ) );
assert_test( isset( $res3['NIFTY 50']['value'] ), 'Returns fallback safely when time budget is consumed' );

echo "\n============================================================\n";
echo "Summary: $passed passed, $failed failed\n";
echo "============================================================\n";

exit( $failed > 0 ? 1 : 0 );
