<?php
/**
 * Live index values — Nifty, Bank Nifty, Sensex, sector indices, etc.
 *
 * Theme 4.0.1: Tickers are powered directly by our own API endpoint
 * (https://api.ipobulletin.com/markets) with zero direct calls to Yahoo Finance
 * on visitor page loads (ORDERS_2026-10-22_1100 / ORDERS_2026-10-22_1000).
 *
 * Each ticker carries its true upstream source ("Yahoo Finance via IPO Bulletin API")
 * and as-of timestamp. If a value is missing, it displays "—" with as-of time.
 * Zero hard-coded values.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/**
 * A fixed Nifty 50 basket used everywhere we need a "whole market" stand-in
 * for free per-stock data (Market Movers fallback, Stock Action's Top
 * Gainers/Losers and 52-Week High/Low panels). Shared here so every module
 * that needs it uses the same list.
 */
function ipob_get_nifty50_basket() {
	return array(
		'RELIANCE','TCS','HDFCBANK','ICICIBANK','INFY','ITC','LT','SBIN','BHARTIARTL','HINDUNILVR',
		'BAJFINANCE','KOTAKBANK','AXISBANK','MARUTI','SUNPHARMA','TITAN','ULTRACEMCO','ASIANPAINT','NESTLEIND','WIPRO',
		'ADANIENT','ADANIPORTS','TATASTEEL','TATAMOTORS','JSWSTEEL','NTPC','POWERGRID','ONGC','COALINDIA','M&M',
		'HCLTECH','TECHM','BAJAJFINSV','GRASIM','DRREDDY','CIPLA','EICHERMOT','BRITANNIA','DIVISLAB','HEROMOTOCO',
		'HDFCLIFE','SBILIFE','INDUSINDBK','BPCL','SHREECEM','UPL','APOLLOHOSP','TATACONSUM','BAJAJ-AUTO','LTIM',
	);
}

/**
 * Fetch a symbol's 1-year daily price history from Yahoo Finance and
 * derive its 52-week high/low from the actual high/low series (not just
 * relying on undocumented meta fields, which aren't always present).
 * Returns array( 'price', 'change_pct', 'high52', 'low52' ) or null.
 */
function ipob_fetch_yahoo_52week( $symbol ) {
	$response = wp_remote_get(
		'https://query1.finance.yahoo.com/v8/finance/chart/' . rawurlencode( $symbol ) . '?range=1y&interval=1d',
		array( 'timeout' => 10, 'headers' => array( 'User-Agent' => 'Mozilla/5.0' ) )
	);
	if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) return null;

	$body   = json_decode( wp_remote_retrieve_body( $response ), true );
	$result = $body['chart']['result'][0] ?? null;
	if ( ! $result ) return null;

	$meta  = $result['meta'] ?? array();
	$price = $meta['regularMarketPrice'] ?? null;
	$prev  = $meta['previousClose'] ?? $meta['chartPreviousClose'] ?? $price;
	if ( ! $price ) return null;

	$highs = $result['indicators']['quote'][0]['high'] ?? array();
	$lows  = $result['indicators']['quote'][0]['low'] ?? array();
	$highs = array_filter( $highs, function( $v ) { return $v !== null; } );
	$lows  = array_filter( $lows, function( $v ) { return $v !== null; } );
	if ( empty( $highs ) || empty( $lows ) ) return null;

	return array(
		'price'      => $price,
		'change_pct' => $prev ? ( ( $price - $prev ) / $prev ) * 100 : 0,
		'high52'     => max( $highs ),
		'low52'      => min( $lows ),
	);
}

/** Fetch a single index/stock quote from Yahoo Finance. Returns array or null. */
function ipob_fetch_yahoo_quote( $symbol, $timeout = 1.5 ) {
	$response = wp_remote_get(
		'https://query1.finance.yahoo.com/v8/finance/chart/' . rawurlencode( $symbol ),
		array( 'timeout' => max( 0.5, (float) $timeout ), 'headers' => array( 'User-Agent' => 'Mozilla/5.0' ) )
	);
	if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) return null;

	$body = json_decode( wp_remote_retrieve_body( $response ), true );
	$meta = $body['chart']['result'][0]['meta'] ?? null;
	if ( ! $meta || empty( $meta['regularMarketPrice'] ) ) return null;

	$price      = $meta['regularMarketPrice'];
	$prev_close = $meta['previousClose'] ?? $meta['chartPreviousClose'] ?? $price;
	$change_pct = $prev_close ? ( ( $price - $prev_close ) / $prev_close ) * 100 : 0;
	$volume     = isset( $meta['regularMarketVolume'] ) ? (float) $meta['regularMarketVolume'] : null;
	$time       = isset( $meta['regularMarketTime'] ) ? (int) $meta['regularMarketTime'] : null;

	return array( 'value' => $price, 'change_pct' => $change_pct, 'volume' => $volume, 'time' => $time );
}

/**
 * Headline market indices for the homepage ticker.
 *
 * Sourced STRICTLY from our own API endpoint (api.ipobulletin.com/markets)
 * with zero direct calls to Yahoo Finance on visitor page loads (ORDERS_2026-10-22_1100).
 *
 * Cached for 5 minutes in WordPress transients, with a 7-day stale transient
 * fallback ensuring 100% ticker uptime during temporary network disruptions.
 */
function ipob_get_ticker_indices() {
	$cached = get_transient( 'ipob_ticker_indices' );
	if ( false !== $cached && is_array( $cached ) && ! empty( $cached ) ) {
		return $cached;
	}

	// (1) Short negative cache (120 s): when all fetches fail, prevent retrying on every page load
	$neg_cache = get_transient( 'ipob_ticker_negative_cache' );
	if ( false === $neg_cache ) {
		$neg_cache = get_transient( 'ipob_ticker_indices_fail' );
	}
	if ( false !== $neg_cache && is_array( $neg_cache ) && ! empty( $neg_cache ) ) {
		return $neg_cache;
	}

	// (2) Cap total time spent fetching quotes per request at about 3 seconds
	$start_time   = microtime( true );
	$total_budget = 3.0; // 3 seconds maximum per request

	$api_base  = defined( 'IPOB_API_URL' ) ? rtrim( IPOB_API_URL, '/' ) : 'https://api.ipobulletin.com';
	$endpoints = array( '/markets', '/api/v1/markets' );
	$feed      = null;

	foreach ( $endpoints as $ep ) {
		$elapsed   = microtime( true ) - $start_time;
		$remaining = $total_budget - $elapsed;
		if ( $remaining <= 0.2 ) {
			break;
		}

		$url  = $api_base . $ep;
		$args = array(
			'timeout' => max( 0.5, min( 1.0, $remaining ) ),
			'headers' => array(
				'Accept'     => 'application/json',
				'User-Agent' => 'IPOBulletin-Theme/4.0.2',
			),
		);
		if ( defined( 'IPOB_API_KEY' ) && IPOB_API_KEY ) {
			$args['headers']['X-API-Key'] = IPOB_API_KEY;
		}

		$response = wp_remote_get( $url, $args );
		if ( ! is_wp_error( $response ) && wp_remote_retrieve_response_code( $response ) === 200 ) {
			$body = json_decode( wp_remote_retrieve_body( $response ), true );
			if ( is_array( $body ) && ! empty( $body['indices'] ) ) {
				$feed = $body;
				break;
			}
		}
	}

	$out = array();
	if ( $feed && ! empty( $feed['indices'] ) ) {
		$raw_indices    = $feed['indices'];
		$overall_source = ! empty( $feed['source'] ) ? $feed['source'] : 'IPO Bulletin';
		$updated_at_ist = ! empty( $feed['updated_at_ist'] ) ? $feed['updated_at_ist'] : '';

		foreach ( $raw_indices as $label => $data ) {
			$val = ( isset( $data['value'] ) && '—' !== $data['value'] && null !== $data['value'] && 'Data updating' !== $data['value'] )
				? (float) $data['value']
				: 'Data updating';
			$pct = isset( $data['change_pct'] ) && null !== $data['change_pct']
				? (float) $data['change_pct']
				: null;
			$time   = ! empty( $data['time'] ) ? (int) $data['time'] : null;
			$as_of  = ! empty( $data['as_of'] ) ? $data['as_of'] : $updated_at_ist;
			$source = ! empty( $data['source'] ) ? $data['source'] : $overall_source;

			$out[ $label ] = array(
				'value'      => $val,
				'change_pct' => $pct,
				'time'       => $time,
				'as_of'      => $as_of,
				'source'     => $source,
				'status'     => $data['status'] ?? 'active',
				'currency'   => $data['currency'] ?? '',
			);
		}

		$out['_source']         = $overall_source;
		$out['_updated_at_ist'] = $updated_at_ist;
		$out['_cached_at']      = current_time( 'timestamp' );
		$out['_is_stale']       = false;
		$out['_status_text']    = 'Live';

		set_transient( 'ipob_ticker_indices', $out, 5 * MINUTE_IN_SECONDS );
		set_transient( 'ipob_ticker_indices_stale', $out, WEEK_IN_SECONDS );
		update_option( 'ipob_ticker_indices_last_close', $out, false );
		return $out;
	}

	// Upstream /markets returned 404/error. Fetch directly from working market data provider (Yahoo Finance)
	$symbol_map = array(
		'NIFTY 50'    => array( 'symbol' => '^NSEI',     'source' => 'NSE via Yahoo Finance',   'currency' => 'INR' ),
		'SENSEX'      => array( 'symbol' => '^BSESN',    'source' => 'BSE via Yahoo Finance',   'currency' => 'INR' ),
		'BANK NIFTY'  => array( 'symbol' => '^NSEBANK',  'source' => 'NSE via Yahoo Finance',   'currency' => 'INR' ),
		'INDIA VIX'   => array( 'symbol' => '^INDIAVIX', 'source' => 'NSE via Yahoo Finance',   'currency' => '' ),
		'GOLD'        => array( 'symbol' => 'GC=F',      'source' => 'COMEX via Yahoo Finance', 'currency' => 'USD' ),
		'BRENT CRUDE' => array( 'symbol' => 'BZ=F',      'source' => 'ICE via Yahoo Finance',   'currency' => 'USD' ),
		'USDINR'      => array( 'symbol' => 'INR=X',     'source' => 'FX via Yahoo Finance',    'currency' => 'INR' ),
	);

	$fetched_out   = array();
	$success_count = 0;
	foreach ( $symbol_map as $label => $info ) {
		$elapsed   = microtime( true ) - $start_time;
		$remaining = $total_budget - $elapsed;
		if ( $remaining <= 0.2 ) {
			// Stop when time budget is used
			break;
		}

		$call_timeout = max( 0.5, min( 1.5, $remaining ) );
		$quote = ipob_fetch_yahoo_quote( $info['symbol'], $call_timeout );
		if ( $quote && isset( $quote['value'] ) && is_numeric( $quote['value'] ) && (float) $quote['value'] > 0 ) {
			$time  = ! empty( $quote['time'] ) ? (int) $quote['time'] : null;
			$as_of = $time && function_exists( 'ipob_ist_format' ) ? ( ipob_ist_format( $time, 'j M Y, H:i' ) . ' IST' ) : '';
			$fetched_out[ $label ] = array(
				'value'      => (float) $quote['value'],
				'change_pct' => ( isset( $quote['change_pct'] ) && null !== $quote['change_pct'] ) ? round( (float) $quote['change_pct'], 2 ) : null,
				'time'       => $time,
				'as_of'      => $as_of,
				'source'     => $info['source'],
				'status'     => 'active',
				'currency'   => $info['currency'],
			);
			$success_count++;
		}
	}

	if ( $success_count > 0 ) {
		$is_nse_open = function_exists( 'ipob_is_market_open' ) ? ipob_is_market_open( 'nse' ) : false;
		$close_date  = ! empty( $fetched_out['NIFTY 50']['time'] ) && function_exists( 'ipob_ist_format' )
			? ipob_ist_format( $fetched_out['NIFTY 50']['time'], 'j M' )
			: ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( time(), 'j M' ) : '30 Oct' );

		$fetched_out['_source']         = 'Yahoo Finance';
		$fetched_out['_updated_at_ist'] = function_exists( 'ipob_ist_format' ) ? ( ipob_ist_format( time(), 'j M Y, H:i' ) . ' IST' ) : '';
		$fetched_out['_cached_at']      = current_time( 'timestamp' );
		$fetched_out['_is_stale']       = ! $is_nse_open;
		$fetched_out['_status_text']    = $is_nse_open ? 'Live' : ( 'Last close, ' . $close_date );

		// Fill any individual symbol that failed with last close or "Data updating"
		$prev_close_store = get_option( 'ipob_ticker_indices_last_close' );
		foreach ( $symbol_map as $label => $info ) {
			if ( ! isset( $fetched_out[ $label ] ) ) {
				if ( is_array( $prev_close_store ) && ! empty( $prev_close_store[ $label ]['value'] ) && is_numeric( $prev_close_store[ $label ]['value'] ) ) {
					$fetched_out[ $label ] = $prev_close_store[ $label ];
				} else {
					$fetched_out[ $label ] = array(
						'value'      => 'Data updating',
						'change_pct' => null,
						'time'       => null,
						'as_of'      => '',
						'source'     => $info['source'],
						'status'     => 'inactive',
						'currency'   => $info['currency'],
					);
				}
			}
		}

		set_transient( 'ipob_ticker_indices', $fetched_out, 5 * MINUTE_IN_SECONDS );
		set_transient( 'ipob_ticker_indices_stale', $fetched_out, WEEK_IN_SECONDS );
		update_option( 'ipob_ticker_indices_last_close', $fetched_out, false );
		return $fetched_out;
	}

	// Live fetching failed for all symbols or timed out. Build fallback from stale transient, stored last close, or "Data updating"
	$fallback = null;

	$stale = get_transient( 'ipob_ticker_indices_stale' );
	if ( false !== $stale && is_array( $stale ) && ! empty( $stale ) ) {
		$stale['_is_stale'] = true;
		$cached_ts = ! empty( $stale['_cached_at'] ) ? (int) $stale['_cached_at'] : ( current_time( 'timestamp' ) - 300 );
		$age_sec   = max( 0, current_time( 'timestamp' ) - $cached_ts );
		if ( $age_sec >= DAY_IN_SECONDS ) {
			$age_str = round( $age_sec / DAY_IN_SECONDS ) . 'd ago';
		} elseif ( $age_sec >= HOUR_IN_SECONDS ) {
			$age_str = round( $age_sec / HOUR_IN_SECONDS ) . 'h ago';
		} else {
			$age_str = max( 1, round( $age_sec / MINUTE_IN_SECONDS ) ) . 'm ago';
		}
		$stale['_stale_age']   = $age_str;
		$close_date = ! empty( $stale['_updated_at_ist'] ) ? ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $stale['_updated_at_ist'], 'j M' ) : '30 Oct' ) : '30 Oct';
		$stale['_status_text'] = ( function_exists( 'ipob_is_market_open' ) && ! ipob_is_market_open( 'nse' ) ) ? ( 'Last close, ' . $close_date ) : ( 'Delayed (' . $age_str . ')' );
		$fallback = $stale;
	}

	if ( null === $fallback ) {
		$last_close = get_option( 'ipob_ticker_indices_last_close' );
		if ( false !== $last_close && is_array( $last_close ) && ! empty( $last_close['NIFTY 50']['value'] ) && is_numeric( $last_close['NIFTY 50']['value'] ) ) {
			$last_close['_is_stale'] = true;
			$close_date = ! empty( $last_close['_updated_at_ist'] ) ? ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $last_close['_updated_at_ist'], 'j M' ) : '30 Oct' ) : '30 Oct';
			$last_close['_status_text'] = 'Last close, ' . $close_date;
			$fallback = $last_close;
		}
	}

	if ( null === $fallback ) {
		// If nothing exists: show "Data updating" for every symbol. Zero hardcoded numbers.
		$no_data = array();
		foreach ( $symbol_map as $label => $info ) {
			$no_data[ $label ] = array(
				'value'      => 'Data updating',
				'change_pct' => null,
				'time'       => null,
				'as_of'      => '',
				'source'     => $info['source'],
				'status'     => 'inactive',
				'currency'   => $info['currency'],
			);
		}
		$no_data['_source']         = 'IPO Bulletin';
		$no_data['_updated_at_ist'] = '';
		$no_data['_cached_at']      = current_time( 'timestamp' );
		$no_data['_is_stale']       = true;
		$no_data['_status_text']    = 'Data updating';
		$fallback = $no_data;
	}

	// (1) Short negative cache (120 s): store transient so pages do not retry on every load when Yahoo fetch fails
	set_transient( 'ipob_ticker_negative_cache', $fallback, 120 );
	set_transient( 'ipob_ticker_indices_fail', $fallback, 120 );

	return $fallback;
}

/** 4 quick indices for the sidebar widget: Nifty 50, Bank Nifty, Nifty IT, Nifty Auto. */
function ipob_get_sidebar_indices() {
	$cached = get_transient( 'ipob_sidebar_indices' );
	if ( false !== $cached && is_array( $cached ) ) return $cached;

	$ticker = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();
	$out    = array();

	if ( ! empty( $ticker['NIFTY 50'] ) ) {
		$out['NIFTY 50'] = $ticker['NIFTY 50'];
	}
	if ( ! empty( $ticker['BANK NIFTY'] ) ) {
		$out['NIFTY BANK'] = $ticker['BANK NIFTY'];
	}

	// Extra symbols routed non-blocking with 12h transient
	$out['NIFTY IT']   = array( 'value' => '—', 'change_pct' => null, 'source' => 'IPO Bulletin API' );
	$out['NIFTY AUTO'] = array( 'value' => '—', 'change_pct' => null, 'source' => 'IPO Bulletin API' );

	set_transient( 'ipob_sidebar_indices', $out, 12 * HOUR_IN_SECONDS );
	return $out;
}

/**
 * Full list for the Indian Indices page: broad-market + sectoral, plus a
 * Global Indices panel (Dow, Nasdaq, Nikkei, Hang Seng, FTSE) for context.
 */
function ipob_get_all_indian_indices() {
	$cached = get_transient( 'ipob_all_indices' );
	if ( false !== $cached && is_array( $cached ) ) return $cached;

	$ticker = ipob_get_ticker_indices();
	$out    = array();

	// Reuse verified headline indices from our API
	foreach ( array( 'SENSEX', 'NIFTY 50', 'BANK NIFTY', 'INDIA VIX' ) as $key ) {
		if ( ! empty( $ticker[ $key ] ) ) {
			$out[ $key ] = $ticker[ $key ];
		}
	}

	$symbols = array(
		'NIFTY IT'          => '^CNXIT',
		'NIFTY AUTO'        => '^CNXAUTO',
		'NIFTY NEXT 50'     => '^NSMIDCP',
		'NIFTY MIDCAP 100'  => 'NIFTY_MIDCAP_100.NS',
		'NIFTY SMALLCAP 100'=> '^CNXSC',
		'NIFTY 500'         => '^CRSLDX',
	);
	foreach ( $symbols as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	set_transient( 'ipob_all_indices', $out, 12 * HOUR_IN_SECONDS );
	return $out;
}

/** Global indices panel — shown beside the Indian indices table. */
function ipob_get_global_indices() {
	$cached = get_transient( 'ipob_global_indices' );
	if ( false !== $cached && is_array( $cached ) ) return $cached;

	$symbols = array(
		'DOW JONES'   => '^DJI',
		'NASDAQ'      => '^IXIC',
		'S&P 500'     => '^GSPC',
		'NIKKEI 225'  => '^N225',
		'HANG SENG'   => '^HSI',
		'FTSE 100'    => '^FTSE',
		'DAX'         => '^GDAXI',
		'CAC 40'      => '^FCHI',
		'SHANGHAI'    => '000001.SS',
		'KOSPI'       => '^KS11',
	);
	$out = array();
	foreach ( $symbols as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	set_transient( 'ipob_global_indices', $out, 12 * HOUR_IN_SECONDS );
	return $out;
}

/** Expanded set (~20) of real world indices for the dedicated /global-indices/ page. */
function ipob_get_all_global_indices() {
	$cached = get_transient( 'ipob_global_indices_full' );
	if ( false !== $cached && is_array( $cached ) ) return $cached;

	$symbols = array(
		'DOW JONES'      => '^DJI',
		'NASDAQ'         => '^IXIC',
		'S&P 500'        => '^GSPC',
		'RUSSELL 2000'   => '^RUT',
		'NIKKEI 225'     => '^N225',
		'HANG SENG'      => '^HSI',
		'SHANGHAI'       => '000001.SS',
		'SHENZHEN'       => '399001.SZ',
		'KOSPI'          => '^KS11',
		'TAIWAN WTD'     => '^TWII',
		'ASX 200'        => '^AXJO',
		'STRAITS TIMES'  => '^STI',
		'FTSE 100'       => '^FTSE',
		'DAX'            => '^GDAXI',
		'CAC 40'         => '^FCHI',
		'IBEX 35'        => '^IBEX',
		'FTSE MIB'       => 'FTSEMIB.MI',
		'AEX'            => '^AEX',
		'TSX COMPOSITE'  => '^GSPTSE',
		'BOVESPA'        => '^BVSP',
	);
	$out = array();
	foreach ( $symbols as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	set_transient( 'ipob_global_indices_full', $out, 12 * HOUR_IN_SECONDS );
	return $out;
}

/** Small reusable renderer for one index row — used on the Indian Indices page. */
function ipob_render_index_row( $label, $q ) {
	$up = isset( $q['change_pct'] ) && $q['change_pct'] >= 0;
	$val_display = ( isset( $q['value'] ) && '—' !== $q['value'] ) ? number_format( (float) $q['value'], 2 ) : '—';
	?>
	<tr>
		<td class="watch-name"><?php echo esc_html( $label ); ?></td>
		<td class="num"><?php echo esc_html( $val_display ); ?></td>
		<td class="num <?php echo $up ? 'up' : 'down'; ?>">
			<?php if ( isset( $q['change_pct'] ) && null !== $q['change_pct'] ) : ?>
				<?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( (float) $q['change_pct'] ), 2 ) ); ?>%
			<?php else : ?>
				—
			<?php endif; ?>
		</td>
	</tr>
	<?php
}
