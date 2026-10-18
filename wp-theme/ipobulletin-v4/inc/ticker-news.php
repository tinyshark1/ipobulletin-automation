<?php
/**
 * IPO Bulletin — "tap a ticker to see news" feature.
 *
 * Reuses the exact same RSS-aggregation pattern as Market Pulse, but scoped
 * to a single company/symbol via Google News' public RSS search endpoint
 * (news.google.com/rss/search?q=...) — this is the realistic free
 * equivalent of "Google Finance API" for per-stock news, since no such
 * public API actually exists (see inline note).
 *
 * Any element on the site with class="ipob-newsable" and a
 * data-company="Company Name" attribute becomes tappable: clicking it
 * fires a small AJAX request to this endpoint and shows a popover with
 * the 4 most recent headlines mentioning that company, each linking to
 * its original publisher.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** Fetch recent news for one company/stock name via Google News RSS search. */
function ipob_get_ticker_news( $company_name ) {
	$key = 'ipob_ticker_news_' . md5( strtolower( $company_name ) );
	$cached = get_transient( $key );
	if ( false !== $cached ) return $cached;

	$query = rawurlencode( $company_name . ' share OR stock OR IPO' );
	$url   = "https://news.google.com/rss/search?q={$query}&hl=en-IN&gl=IN&ceid=IN:en";

	$rss = fetch_feed( $url );
	if ( is_wp_error( $rss ) ) {
		$stale = get_transient( $key . '_stale' );
		return $stale ? $stale : array();
	}

	$items = $rss->get_items( 0, 4 );
	$out = array();
	foreach ( $items as $item ) {
		// Google News RSS titles are usually "Headline - Publisher" — split for a cleaner display.
		$raw_title = $item->get_title();
		$source    = $item->get_source() ? $item->get_source()->get_title() : '';
		$title     = $raw_title;
		if ( $source && strpos( $raw_title, ' - ' . $source ) !== false ) {
			$title = str_replace( ' - ' . $source, '', $raw_title );
		}
		$out[] = array(
			'title'  => $title,
			'source' => $source ? $source : 'News',
			'link'   => $item->get_permalink(),
		);
	}

	if ( ! empty( $out ) ) {
		set_transient( $key, $out, 30 * MINUTE_IN_SECONDS );
		set_transient( $key . '_stale', $out, DAY_IN_SECONDS );
	}
	return $out;
}

/** AJAX endpoint: wp-admin/admin-ajax.php?action=ipob_get_news&company=... */
function ipob_ajax_get_ticker_news() {
	$company = isset( $_GET['company'] ) ? sanitize_text_field( wp_unslash( $_GET['company'] ) ) : '';
	if ( ! $company ) wp_send_json_error();

	$news = ipob_get_ticker_news( $company );
	wp_send_json_success( array( 'company' => $company, 'news' => $news ) );
}
add_action( 'wp_ajax_ipob_get_news', 'ipob_ajax_get_ticker_news' );
add_action( 'wp_ajax_nopriv_ipob_get_news', 'ipob_ajax_get_ticker_news' );

/** Pass the ajax URL to the front-end script. */
function ipob_ticker_news_localize() {
	wp_localize_script( 'ipob-main', 'ipobNews', array(
		'ajaxUrl' => admin_url( 'admin-ajax.php' ),
	) );
}
add_action( 'wp_enqueue_scripts', 'ipob_ticker_news_localize', 20 );
