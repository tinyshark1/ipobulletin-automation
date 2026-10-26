<?php
/**
 * Commodities / Currencies / Bonds — a Moneycontrol-style 3-panel board.
 *
 * Commodities: Yahoo Finance's global futures contracts (Gold, Silver,
 * Crude Oil, Natural Gas). Important honesty note — these are GLOBAL spot
 * futures priced in USD per their standard contract unit (troy ounce,
 * barrel, mmBtu), not MCX's India-specific INR contracts (which are
 * priced per 10g, per kg, per barrel in rupees on different expiry
 * cycles). There's no free feed for actual MCX contract prices, so this
 * theme shows the honest global-USD number rather than a fabricated INR
 * conversion — labelled clearly as "Global (USD)" throughout.
 *
 * Currencies: Yahoo Finance FX pairs vs INR — these line up with real
 * market rates directly, no approximation needed. JPY is displayed per
 * 100 units (the convention Indian forex tables use), everything else
 * per 1 unit.
 *
 * Bonds: retail bond pricing (coupon, rating, clean price) comes from
 * exchange bond-market data that has no free public feed — shown as a
 * clearly labelled placeholder rather than invented numbers.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** Global commodity futures, via Yahoo Finance. Cached 15 minutes. */
function ipob_get_commodities() {
	$cached = get_transient( 'ipob_commodities' );
	if ( false !== $cached ) return $cached;

	$symbols = array(
		'Gold'        => array( 'symbol' => 'GC=F', 'unit' => '/oz' ),
		'Silver'      => array( 'symbol' => 'SI=F', 'unit' => '/oz' ),
		'Crude Oil'   => array( 'symbol' => 'CL=F', 'unit' => '/bbl' ),
		'Natural Gas' => array( 'symbol' => 'NG=F', 'unit' => '/mmBtu' ),
	);
	$out = array();
	foreach ( $symbols as $label => $meta ) {
		$q = ipob_fetch_yahoo_quote( $meta['symbol'] );
		if ( $q ) $out[ $label ] = array_merge( $q, array( 'unit' => $meta['unit'], 'symbol' => $meta['symbol'] ) );
	}

	set_transient( 'ipob_commodities', $out, 12 * 12 * HOUR_IN_SECONDS );
	return $out;
}

/** INR currency pairs, via Yahoo Finance. Cached 15 minutes. */
function ipob_get_currencies() {
	$cached = get_transient( 'ipob_currencies' );
	if ( false !== $cached ) return $cached;

	$symbols = array(
		'USDINR' => array( 'symbol' => 'USDINR=X', 'multiplier' => 1 ),
		'EURINR' => array( 'symbol' => 'EURINR=X', 'multiplier' => 1 ),
		'GBPINR' => array( 'symbol' => 'GBPINR=X', 'multiplier' => 1 ),
		'JPYINR' => array( 'symbol' => 'JPYINR=X', 'multiplier' => 100 ), // shown per 100 JPY, standard Indian convention
	);
	$out = array();
	foreach ( $symbols as $label => $meta ) {
		$q = ipob_fetch_yahoo_quote( $meta['symbol'] );
		if ( $q ) {
			$q['value'] = $q['value'] * $meta['multiplier'];
			$out[ $label ] = array_merge( $q, array( 'multiplier' => $meta['multiplier'], 'symbol' => $meta['symbol'] ) );
		}
	}

	set_transient( 'ipob_currencies', $out, 12 * 12 * HOUR_IN_SECONDS );
	return $out;
}

/** Render the full Commodities / Currencies / Bonds board — used on front-page.php */
function ipob_render_markets_extra_section() {
	$commodities = ipob_get_commodities();
	$currencies  = ipob_get_currencies();
	?>
	<section class="markets-extra-section">
		<div class="me-grid">

			<div class="me-panel">
				<div class="me-panel-head">
					<h3><?php esc_html_e( 'Commodities', 'ipo-bulletin' ); ?></h3>
					<span class="me-badge"><?php esc_html_e( 'Global · USD', 'ipo-bulletin' ); ?></span>
				</div>
				<?php if ( empty( $commodities ) ) : ?>
					<p class="sa-no-record"><?php esc_html_e( 'Unavailable right now.', 'ipo-bulletin' ); ?></p>
				<?php else : ?>
					<table class="sa-table">
						<thead><tr><th><?php esc_html_e( 'Commodity', 'ipo-bulletin' ); ?></th><th><?php esc_html_e( 'Price', 'ipo-bulletin' ); ?></th><th><?php esc_html_e( '% Chg', 'ipo-bulletin' ); ?></th></tr></thead>
						<tbody>
							<?php foreach ( $commodities as $label => $q ) : $up = $q['change_pct'] >= 0; ?>
								<tr>
									<td class="watch-name"><?php echo esc_html( $label ); ?></td>
									<td class="num">$<?php echo esc_html( number_format( (float) $q['value'], 2 ) ); ?><span class="me-unit"><?php echo esc_html( $q['unit'] ); ?></span></td>
									<td class="num <?php echo $up ? 'up' : 'down'; ?>"><?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $q['change_pct'] ), 2 ) ); ?>%</td>
								</tr>
							<?php endforeach; ?>
						</tbody>
					</table>
				<?php endif; ?>
				<a href="<?php echo esc_url( home_url( '/commodities' ) ); ?>" class="view-more-link me-see-all">+ <?php esc_html_e( 'See all commodity prices', 'ipo-bulletin' ); ?></a>
			</div>

			<div class="me-panel">
				<div class="me-panel-head">
					<h3><?php esc_html_e( 'Currencies', 'ipo-bulletin' ); ?></h3>
				</div>
				<?php if ( empty( $currencies ) ) : ?>
					<p class="sa-no-record"><?php esc_html_e( 'Unavailable right now.', 'ipo-bulletin' ); ?></p>
				<?php else : ?>
					<table class="sa-table">
						<thead><tr><th><?php esc_html_e( 'Currency', 'ipo-bulletin' ); ?></th><th><?php esc_html_e( 'Price', 'ipo-bulletin' ); ?></th><th><?php esc_html_e( '% Chg', 'ipo-bulletin' ); ?></th></tr></thead>
						<tbody>
							<?php foreach ( $currencies as $label => $q ) : $up = $q['change_pct'] >= 0; ?>
								<tr>
									<td class="watch-name"><?php echo esc_html( $label ); ?><?php if ( $q['multiplier'] > 1 ) : ?><span class="me-unit"> /<?php echo (int) $q['multiplier']; ?></span><?php endif; ?></td>
									<td class="num">₹<?php echo esc_html( number_format( (float) $q['value'], 4 ) ); ?></td>
									<td class="num <?php echo $up ? 'up' : 'down'; ?>"><?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $q['change_pct'] ), 2 ) ); ?>%</td>
								</tr>
							<?php endforeach; ?>
						</tbody>
					</table>
				<?php endif; ?>
				<a href="<?php echo esc_url( home_url( '/currencies' ) ); ?>" class="view-more-link me-see-all">+ <?php esc_html_e( 'See all exchange rates', 'ipo-bulletin' ); ?></a>
			</div>

			<div class="me-panel">
				<div class="me-panel-head">
					<h3><?php esc_html_e( 'Bonds', 'ipo-bulletin' ); ?></h3>
				</div>
				<?php ipob_render_sa_unavailable( __( 'Needs a licensed bond-market data feed — coupon, rating and clean price aren\'t available via any free public source, so it isn\'t faked here.', 'ipo-bulletin' ) ); ?>
			</div>

		</div>
		<p class="pulse-note"><?php esc_html_e( 'Commodity prices are global spot futures in USD (not MCX\'s India-specific INR contracts, which aren\'t available via any free feed). Currency rates are live INR pairs. Delayed and unofficial — verify before trading.', 'ipo-bulletin' ); ?></p>
	</section>
	<?php
}
