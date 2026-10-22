<?php
/**
 * "Recently Listed" price thumbnail — India-first.
 *
 * There is no official free real-time price API for NSE/BSE. This uses
 * Yahoo Finance's public quote endpoint (free, no key, widely used by
 * open-source Indian stock trackers via the .NS/.BO ticker suffix) to show
 * delayed prices for stocks that listed in roughly the last 30 days.
 *
 * This is an unofficial source and can occasionally go down or rate-limit —
 * the widget fails quietly and just shows nothing rather than breaking the
 * page. If you later add a paid market-data API, swap the fetch function
 * below only; the markup stays the same.
 *
 * Symbols come from ipoalerts.in's "listed" status IPOs automatically —
 * no manual list to maintain.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

function ipob_get_recently_listed_prices() {
	$cached = get_transient( 'ipob_recent_prices' );
	if ( false !== $cached ) return $cached;

	$listed = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_calendar_data( 'listed' ) : array();
	if ( empty( $listed ) ) return array();

	// Only stocks listed in the last 30 days, capped at 8 for the widget.
	$cutoff = strtotime( '-30 days' );
	$recent = array();
	foreach ( $listed as $ipo ) {
		$listing_date = isset( $ipo['listingDate'] ) ? strtotime( $ipo['listingDate'] ) : false;
		if ( $listing_date && $listing_date >= $cutoff && ! empty( $ipo['symbol'] ) ) {
			$recent[] = $ipo;
		}
	}
	$recent = array_slice( $recent, 0, 8 );
	if ( empty( $recent ) ) return array();

	$results = array();
	foreach ( $recent as $ipo ) {
		$symbol = strtoupper( $ipo['symbol'] );
		$yahoo_symbol = $symbol . '.NS'; // NSE suffix; falls back gracefully if not found

		$response = wp_remote_get(
			'https://query1.finance.yahoo.com/v8/finance/chart/' . rawurlencode( $yahoo_symbol ),
			array( 'timeout' => 8, 'headers' => array( 'User-Agent' => 'Mozilla/5.0' ) )
		);
		if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) continue;

		$body = json_decode( wp_remote_retrieve_body( $response ), true );
		$meta = $body['chart']['result'][0]['meta'] ?? null;
		if ( ! $meta || empty( $meta['regularMarketPrice'] ) ) continue;

		$price      = $meta['regularMarketPrice'];
		$prev_close = $meta['previousClose'] ?? $meta['chartPreviousClose'] ?? $price;
		$change_pct = $prev_close ? ( ( $price - $prev_close ) / $prev_close ) * 100 : 0;

		$results[] = array(
			'name'       => isset( $ipo['companyName'] ) ? $ipo['companyName'] : $symbol,
			'symbol'     => $symbol,
			'price'      => $price,
			'change_pct' => $change_pct,
		);
	}

	// Cache for 15 minutes — enough to feel "live" without hammering the free endpoint.
	set_transient( 'ipob_recent_prices', $results, 15 * MINUTE_IN_SECONDS );
	return $results;
}

/** Render the "Recently Listed" price grid — used on front-page.php */
function ipob_render_recently_listed() {
	$stocks = ipob_get_recently_listed_prices();
	if ( empty( $stocks ) ) return;
	?>
	<section class="recent-listings">
		<div class="section-head">
			<h2><?php esc_html_e( 'Recently listed — live price', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'Delayed NSE data · India', 'ipo-bulletin' ); ?></span>
		</div>
		<div class="price-grid">
			<?php foreach ( $stocks as $s ) :
				$up = $s['change_pct'] >= 0;
			?>
				<div class="price-card">
					<span class="price-name"><?php echo esc_html( $s['name'] ); ?></span>
					<span class="price-symbol"><?php echo esc_html( $s['symbol'] ); ?></span>
					<span class="price-value">₹<?php echo esc_html( number_format( (float) $s['price'], 2 ) ); ?></span>
					<span class="price-change <?php echo $up ? 'up' : 'down'; ?>">
						<?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $s['change_pct'] ), 2 ) ); ?>%
					</span>
				</div>
			<?php endforeach; ?>
		</div>
		<p class="pulse-note"><?php esc_html_e( 'Prices are delayed and sourced from an unofficial free feed — verify on your broker terminal before trading.', 'ipo-bulletin' ); ?></p>
	</section>
	<?php
}
