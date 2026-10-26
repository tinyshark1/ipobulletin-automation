<?php
/**
 * IPO Bulletin — listed-IPO performance layer.
 *
 * For every IPO that has already listed, this pulls the live/latest price
 * via Yahoo Finance (same free technique used everywhere else in this
 * theme) and works out:
 *   - LTP vs issue price (listing-day gain/loss)
 *   - 52-week high / low
 *   - percentage move over 1D / 10D / 30D / 1Y (customisable on the card)
 *
 * Data source for the price history: Yahoo Finance's free public "chart"
 * endpoint, which — unlike the plain quote endpoint used elsewhere —
 * also accepts a &range= parameter and returns a full array of historical
 * closes. Same endpoint family, no key required, same fail-quietly design
 * as the rest of this theme.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/**
 * Fetch historical daily closes for a symbol over a given range.
 * $range one of: '1mo','3mo','6mo','1y' (Yahoo's own vocabulary).
 * Returns array of [ 'date' => 'Y-m-d', 'close' => float ] or null on failure.
 */
function ipob_fetch_yahoo_history( $symbol, $range = '1y' ) {
	$url = sprintf(
		'https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d',
		rawurlencode( $symbol ),
		rawurlencode( $range )
	);
	$response = wp_remote_get( $url, array( 'timeout' => 3, 'headers' => array( 'User-Agent' => 'Mozilla/5.0' ) ) );
	if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) return null;

	$body   = json_decode( wp_remote_retrieve_body( $response ), true );
	$result = $body['chart']['result'][0] ?? null;
	if ( ! $result || empty( $result['timestamp'] ) ) return null;

	$timestamps = $result['timestamp'];
	$closes     = $result['indicators']['quote'][0]['close'] ?? array();
	$out = array();
	foreach ( $timestamps as $i => $ts ) {
		if ( ! isset( $closes[ $i ] ) || $closes[ $i ] === null ) continue;
		$out[] = array(
			'date'  => gmdate( 'Y-m-d', $ts ),
			'close' => (float) $closes[ $i ],
		);
	}
	return $out ?: null;
}

/**
 * Full performance snapshot for one listed IPO/stock symbol.
 * $symbol should be the NSE symbol without suffix, e.g. "TATATECH".
 * Cached 15 minutes per symbol.
 */
function ipob_get_ipo_performance( $symbol, $issue_price = null ) {
	static $live_fetches = 0;
	$transient_key = 'ipob_perf_' . sanitize_key( $symbol );
	$cached = get_transient( $transient_key );
	if ( false !== $cached ) return $cached;

	if ( $live_fetches >= 5 ) {
		$stale = get_transient( $transient_key . '_stale' );
		return $stale ? $stale : null;
	}
	$live_fetches++;

	$clean_symbol = trim( $symbol );
	$yahoo_symbol = ( strpos( $clean_symbol, '.' ) !== false ) ? $clean_symbol : ( $clean_symbol . '.NS' );
	$history = ipob_fetch_yahoo_history( $yahoo_symbol, '1y' );
	if ( ! $history && strpos( $clean_symbol, '.' ) === false ) {
		// Fallback for BSE-listed or SME issues
		$history = ipob_fetch_yahoo_history( $clean_symbol . '.BO', '1y' );
	}
	if ( ! $history ) {
		$stale = get_transient( $transient_key . '_stale' );
		return $stale ? $stale : null;
	}

	$latest = end( $history );
	$ltp    = $latest['close'];

	$closes_only = wp_list_pluck( $history, 'close' );
	$week52_high = max( $closes_only );
	$week52_low  = min( $closes_only );
	$total_closes = count( $closes_only );

	// Calculate 1D, 10D, 30D, 90D moves reliably:
	// 1. 1D: compare LTP with previous trading session close (or issue price if 1-day old)
	if ( $total_closes >= 2 ) {
		$p1d_base = $closes_only[ $total_closes - 2 ];
	} elseif ( $issue_price && (float) $issue_price > 0 ) {
		$p1d_base = (float) $issue_price;
	} else {
		$p1d_base = $ltp;
	}

	// 2. 10D: look back ~8 trading sessions, or oldest available close/issue price
	$idx_10 = max( 0, $total_closes - 8 );
	$p10_base = $closes_only[ $idx_10 ] ?? ( $issue_price ? (float) $issue_price : $ltp );

	// 3. 30D: look back ~22 trading sessions (1 month), or oldest available close/issue price
	$idx_30 = max( 0, $total_closes - 22 );
	$p30_base = $closes_only[ $idx_30 ] ?? ( $issue_price ? (float) $issue_price : $ltp );

	// 4. 90D: look back ~66 trading sessions (3 months), or oldest available close/issue price
	$idx_90 = max( 0, $total_closes - 66 );
	$p90_base = $closes_only[ $idx_90 ] ?? ( $issue_price ? (float) $issue_price : $ltp );

	$ranges = array(
		'1d'  => array(
			'price'   => $p1d_base,
			'percent' => $p1d_base > 0 ? ( ( $ltp - $p1d_base ) / $p1d_base ) * 100 : 0,
		),
		'10d' => array(
			'price'   => $p10_base,
			'percent' => $p10_base > 0 ? ( ( $ltp - $p10_base ) / $p10_base ) * 100 : 0,
		),
		'30d' => array(
			'price'   => $p30_base,
			'percent' => $p30_base > 0 ? ( ( $ltp - $p30_base ) / $p30_base ) * 100 : 0,
		),
		'90d' => array(
			'price'   => $p90_base,
			'percent' => $p90_base > 0 ? ( ( $ltp - $p90_base ) / $p90_base ) * 100 : 0,
		),
	);

	$listing_gain = null;
	if ( $issue_price && (float) $issue_price > 0 ) {
		$listing_gain = ( ( $ltp - (float) $issue_price ) / (float) $issue_price ) * 100;
	}

	$snapshot = array(
		'symbol'       => $symbol,
		'ltp'          => $ltp,
		'week52_high'  => $week52_high,
		'week52_low'   => $week52_low,
		'issue_price'  => $issue_price ? (float) $issue_price : null,
		'listing_gain' => $listing_gain,
		'ranges'       => $ranges,
		// Trimmed daily series for the customizable chart (labels + closes).
		'chart_1m'  => array_slice( $history, -22 ),
		'chart_3m'  => array_slice( $history, -66 ),
		'chart_1y'  => $history,
	);

	set_transient( $transient_key, $snapshot, 12 * 12 * HOUR_IN_SECONDS );
	set_transient( $transient_key . '_stale', $snapshot, DAY_IN_SECONDS );
	return $snapshot;
}
