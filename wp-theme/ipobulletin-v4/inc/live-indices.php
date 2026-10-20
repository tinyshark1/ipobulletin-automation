<?php
/**
 * Live index values — Nifty, Bank Nifty, Sensex, sector indices, etc.
 *
 * Same technique as inc/live-prices.php: Yahoo Finance's free public quote
 * endpoint, no key required. This works for INDEX symbols the same way it
 * works for stock symbols — just a different ticker (e.g. ^NSEI for Nifty
 * 50 instead of a company's .NS symbol).
 *
 * MCX: there is no equivalent free real-time feed for an MCX commodity
 * index (MCX iCOMDEX) — Yahoo Finance doesn't carry it. The market-status
 * dot for MCX (inc/market-status.php) is fully live; a numeric MCX value in
 * the ticker is not, and this file does not fake one. If you later license
 * a commodities data feed, add an 'mcx' entry to ipob_get_ticker_indices().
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

/** The 3 headline indices for the homepage ticker. Cached 5 minutes. */
function ipob_get_ticker_indices() {
	$cached = get_transient( 'ipob_ticker_indices' );
	if ( false !== $cached && ! empty( $cached ) ) return $cached;

	$symbols = array(
		'NIFTY 50'    => '^NSEI',
		'BANK NIFTY'  => '^NSEBANK',
		'SENSEX'      => '^BSESN',
		'INDIA VIX'   => '^INDIAVIX',
		'GOLD'        => 'GC=F',
		'BRENT CRUDE' => 'BZ=F',
		'USDINR'      => 'INR=X',
	);
	$out = array();
	foreach ( $symbols as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	if ( ! empty( $out ) ) {
		set_transient( 'ipob_ticker_indices', $out, 5 * MINUTE_IN_SECONDS );
		set_transient( 'ipob_ticker_indices_stale', $out, WEEK_IN_SECONDS );
		return $out;
	}

	$stale = get_transient( 'ipob_ticker_indices_stale' );
	if ( false !== $stale && ! empty( $stale ) ) {
		return $stale;
	}
	return $out;
}

/** 4 quick indices for the sidebar widget: Nifty 50, Bank Nifty, Nifty IT, Nifty Auto. */
function ipob_get_sidebar_indices() {
	$cached = get_transient( 'ipob_sidebar_indices' );
	if ( false !== $cached ) return $cached;

	$symbols = array(
		'NIFTY 50'   => '^NSEI',
		'NIFTY BANK' => '^NSEBANK',
		'NIFTY IT'   => '^CNXIT',
		'NIFTY AUTO' => '^CNXAUTO',
	);
	$out = array();
	foreach ( $symbols as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	set_transient( 'ipob_sidebar_indices', $out, 10 * MINUTE_IN_SECONDS );
	return $out;
}

/**
 * Full list for the Indian Indices page: broad-market + sectoral, plus a
 * Global Indices panel (Dow, Nasdaq, Nikkei, Hang Seng, FTSE) for context —
 * same layout idea as Moneycontrol's Indian Indices page.
 *
 * Yahoo's own ticker labelling for a couple of these (Next 50, Midcap) is
 * inconsistent between their symbol-lookup and chart pages — these are the
 * best-effort mappings; verify against a second source if you spot one
 * that looks off.
 */
function ipob_get_all_indian_indices() {
	$cached = get_transient( 'ipob_all_indices' );
	if ( false !== $cached ) return $cached;

	$symbols = array(
		'SENSEX'            => '^BSESN',
		'NIFTY 50'          => '^NSEI',
		'NIFTY BANK'        => '^NSEBANK',
		'INDIA VIX'         => '^INDIAVIX',
		'NIFTY IT'          => '^CNXIT',
		'NIFTY AUTO'        => '^CNXAUTO',
		'NIFTY NEXT 50'     => '^NSMIDCP',
		'NIFTY MIDCAP 100'  => 'NIFTY_MIDCAP_100.NS',
		'NIFTY SMALLCAP 100'=> '^CNXSC',
		'NIFTY 500'         => '^CRSLDX',
	);
	$out = array();
	foreach ( $symbols as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	set_transient( 'ipob_all_indices', $out, 10 * MINUTE_IN_SECONDS );
	return $out;
}

/** Global indices panel — shown beside the Indian indices table. */
function ipob_get_global_indices() {
	$cached = get_transient( 'ipob_global_indices' );
	if ( false !== $cached ) return $cached;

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

	set_transient( 'ipob_global_indices', $out, 10 * MINUTE_IN_SECONDS );
	return $out;
}

/** Expanded set (~20) of real world indices for the dedicated /global-indices/ page — same Yahoo source, just a bigger basket. */
function ipob_get_all_global_indices() {
	$cached = get_transient( 'ipob_global_indices_full' );
	if ( false !== $cached ) return $cached;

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

	set_transient( 'ipob_global_indices_full', $out, 10 * MINUTE_IN_SECONDS );
	return $out;
}

/** Small reusable renderer for one index row — used on the Indian Indices page. */
function ipob_render_index_row( $label, $q ) {
	$up = $q['change_pct'] >= 0;
	?>
	<tr>
		<td class="watch-name"><?php echo esc_html( $label ); ?></td>
		<td class="num"><?php echo esc_html( number_format( (float) $q['value'], 2 ) ); ?></td>
		<td class="num <?php echo $up ? 'up' : 'down'; ?>">
			<?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $q['change_pct'] ), 2 ) ); ?>%
		</td>
	</tr>
	<?php
}
