<?php
/**
 * Ticker hover previews. Loads one small deferred script on every front-end page; it does nothing until a
 * visitor hovers, focuses or taps a ticker item, and only then fetches /wp-json/ipob/v1/hub-preview.
 *
 * Inside an element matching the ticker selector (filter `ipob_hubs_ticker_selector`), a ticker item is, in order:
 *   1. any element with data-ipob-term="index:nifty-50" (taxonomy slug or key) - the most reliable;
 *   2. a link to a hub URL (/ipo/…/, /stock/…/, /index/…/);
 *   3. an element matching the item selector (filter `ipob_hubs_ticker_item_selector`), looked up by its visible label
 *      ("NIFTY 50 25,114.30 ▲0.42%" -> the Nifty 50 hub; data-ipob-name="…" overrides the label).
 * Items whose label matches no hub simply get no popover.
 * Themes can print the attribute with ipob_hubs_ticker_attr( 'ipob_index', 'nifty-50' ).
 */

defined( 'ABSPATH' ) || exit;

add_action( 'wp_enqueue_scripts', function () {
	if ( is_admin() || ! apply_filters( 'ipob_hubs_ticker_enabled', true ) ) {
		return;
	}
	wp_enqueue_style( 'ipob-hubs-ticker', IPOB_HUBS_URL . 'assets/ticker.css', array(), IPOB_HUBS_VERSION );
	wp_enqueue_script( 'ipob-hubs-ticker', IPOB_HUBS_URL . 'assets/ticker.js', array(), IPOB_HUBS_VERSION, array( 'in_footer' => true, 'strategy' => 'defer' ) );
	$bases = array();
	foreach ( IPOB_HUBS_TAXONOMIES as $tax => $cfg ) {
		$bases[ $cfg['slug'] ] = $tax;
	}
	wp_add_inline_script(
		'ipob-hubs-ticker',
		'window.ipobHubsTicker=' . wp_json_encode(
			array(
				'endpoint'     => esc_url_raw( rest_url( 'ipob/v1/hub-preview' ) ),
				'selector'     => apply_filters( 'ipob_hubs_ticker_selector', '.ipob-ticker, [data-ipob-ticker], .market-ticker, .ticker-wrap, .ticker-bar, .ipob-market-ticker' ),
				'itemSelector' => apply_filters( 'ipob_hubs_ticker_item_selector', '[data-ipob-name], .ticker-item, .ticker__item, .ipob-ticker-item, li' ),
				'bases'        => $bases,
				'home'         => wp_parse_url( home_url( '/' ), PHP_URL_PATH ) ?: '/',
			)
		) . ';',
		'before'
	);
} );

/** data-ipob-term attribute (escaped) for a ticker item, e.g. in the ipob-fixes ticker markup. */
function ipob_hubs_ticker_attr( $taxonomy, $slug ) {
	return 'data-ipob-term="' . esc_attr( $taxonomy . ':' . sanitize_title( $slug ) ) . '"';
}
