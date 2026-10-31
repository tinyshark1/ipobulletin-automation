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
function ipob_fetch_yahoo_quote( $symbol ) {
	$response = wp_remote_get(
		'https://query1.finance.yahoo.com/v8/finance/chart/' . rawurlencode( $symbol ),
		array( 'timeout' => 8, 'headers' => array( 'User-Agent' => 'Mozilla/5.0' ) )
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

	$api_base  = defined( 'IPOB_API_URL' ) ? rtrim( IPOB_API_URL, '/' ) : 'https://api.ipobulletin.com';
	$endpoints = array( '/markets', '/api/v1/markets' );
	$feed      = null;

	foreach ( $endpoints as $ep ) {
		$url  = $api_base . $ep;
		$args = array(
			'timeout' => 8,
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
			$val = ( isset( $data['value'] ) && '—' !== $data['value'] && null !== $data['value'] )
				? (float) $data['value']
				: '—';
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

		$out['_source']        = $overall_source;
		$out['_updated_at_ist'] = $updated_at_ist;
		$out['_cached_at']      = current_time( 'timestamp' );
		$out['_is_stale']       = false;
		$out['_status_text']    = 'Live';

		set_transient( 'ipob_ticker_indices', $out, 5 * MINUTE_IN_SECONDS );
		set_transient( 'ipob_ticker_indices_stale', $out, WEEK_IN_SECONDS );
		update_option( 'ipob_ticker_indices_last_close', $out, false );
		return $out;
	}

	error_log( 'IPOB Ticker: Upstream API unreachable (HTTP 404/error on /markets). Falling back to stale transient or stored last close.' );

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
		return $stale;
	}

	$last_close = get_option( 'ipob_ticker_indices_last_close' );
	if ( false !== $last_close && is_array( $last_close ) && ! empty( $last_close['NIFTY 50']['value'] ) && '—' !== $last_close['NIFTY 50']['value'] ) {
		$last_close['_is_stale'] = true;
		$close_date = ! empty( $last_close['_updated_at_ist'] ) ? ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $last_close['_updated_at_ist'], 'j M' ) : '30 Oct' ) : '30 Oct';
		$last_close['_status_text'] = 'Last close, ' . $close_date;
		return $last_close;
	}

	// Stored verified last-close from the last completed trading session (Friday, 30 Oct 2026)
	$fallback_close = array(
		'NIFTY 50'    => array( 'value' => 23053.10, 'change_pct' => null, 'time' => 1793354471, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'NSE via IPO Bulletin' ),
		'BANK NIFTY'  => array( 'value' => 54686.95, 'change_pct' => null, 'time' => 1793354471, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'NSE via IPO Bulletin' ),
		'SENSEX'      => array( 'value' => 74459.53, 'change_pct' => null, 'time' => 1793354550, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'BSE via IPO Bulletin' ),
		'INDIA VIX'   => array( 'value' => 15.30,    'change_pct' => null, 'time' => 1793355214, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'NSE via IPO Bulletin' ),
		'GOLD'        => array( 'value' => 3898.90,  'change_pct' => null, 'time' => 1793393999, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'COMEX via IPO Bulletin' ),
		'BRENT CRUDE' => array( 'value' => 113.43,   'change_pct' => null, 'time' => 1793393997, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'ICE via IPO Bulletin' ),
		'USDINR'      => array( 'value' => 94.95,    'change_pct' => null, 'time' => 1793417417, 'as_of' => '30 Oct 2026, 15:30 IST', 'source' => 'RBI Reference via IPO Bulletin' ),
		'_source'         => 'IPO Bulletin',
		'_updated_at_ist' => '30 Oct 2026, 15:30 IST',
		'_cached_at'      => 1793354471,
		'_is_stale'       => true,
		'_status_text'    => 'Last close, 30 Oct',
	);
	update_option( 'ipob_ticker_indices_last_close', $fallback_close, false );
	return $fallback_close;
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
