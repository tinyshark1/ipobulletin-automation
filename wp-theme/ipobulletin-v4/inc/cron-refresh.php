<?php
/**
 * ---------- Background data refresh (the real fix for slow page loads) ----------
 *
 * THE PROBLEM: every data-getter function in this theme (market movers,
 * indices, crypto, GMP, IPO calendar, etc.) already caches its result in a
 * transient — but the FIRST time any of them is called after that cache
 * expires, it has to make a live external HTTP request before it can
 * respond. Several of those requests (NSE's cookie dance, multiple Yahoo
 * calls for a 12-coin crypto grid, a 12-index global board, GitHub feeds,
 * IPO Guru/ipoalerts) can add up to a lot of sequential blocking calls. If
 * that cold-cache moment happens to land on an actual visitor's page load,
 * that visitor waits for all of it — which is almost certainly why the site
 * has felt slow.
 *
 * THE FIX: refresh all of those caches on a schedule, in the background,
 * completely decoupled from any visitor's page load. As long as the
 * schedule keeps running, every real page view finds an already-warm cache
 * and returns instantly — none of the wp_remote_get calls happen during
 * page render at all in normal operation. Nothing about the individual
 * getter functions needs to change; this just calls them proactively so a
 * visitor is never the one waiting on a cold cache.
 *
 * IMPORTANT CAVEAT: WordPress's built-in cron ("WP-Cron") only actually
 * fires when someone visits the site — there's no real background process
 * unless the server itself is configured to hit wp-cron.php on a timer. On
 * a low-traffic site this can mean the "background" refresh still ends up
 * piggybacking on a visitor's request occasionally. For genuinely reliable
 * background refreshing, ask IONOS support (or check their control panel)
 * to add a real server cron job hitting:
 *   https://ipobulletin.com/wp-cron.php
 * every 10-15 minutes. Until that's set up, this still helps a lot (most
 * visits will find a warm cache from someone else's earlier visit), but a
 * real server cron makes it consistent.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** Register a 15-minute cron interval (WordPress only ships hourly/twicedaily/daily by default). */
function ipob_add_cron_interval( $schedules ) {
	$schedules['ipob_15min'] = array(
		'interval' => 15 * MINUTE_IN_SECONDS,
		'display'  => __( 'Every 15 minutes (IPO Bulletin data refresh)', 'ipo-bulletin' ),
	);
	return $schedules;
}
add_filter( 'cron_schedules', 'ipob_add_cron_interval' );

/**
 * Call every live data-getter once, so their transients are warm. Each
 * function already has its own try/cache/fallback logic — this just invokes
 * them; it doesn't duplicate any of that logic.
 */
function ipob_refresh_all_live_data() {
	if ( class_exists( 'IPOB_Data' ) ) {
		IPOB_Data::get_gmp_data();
		// removed untrusted feed
		IPOB_Data::get_calendar_data( 'open' );
		IPOB_Data::get_calendar_data( 'upcoming' );
		IPOB_Data::get_calendar_data( 'listed' );
		// removed untrusted feed
		// removed untrusted feed
		IPOB_Data::get_merged_snapshot();
	}
	if ( function_exists( 'ipob_get_market_movers' ) )   ipob_get_market_movers();
	if ( function_exists( 'ipob_get_global_indices' ) )  ipob_get_global_indices();
	if ( function_exists( 'ipob_get_sidebar_indices' ) ) ipob_get_sidebar_indices();
	if ( function_exists( 'ipob_get_ticker_indices' ) )  ipob_get_ticker_indices();
	if ( function_exists( 'ipob_get_crypto_quotes' ) )   ipob_get_crypto_quotes();
}
add_action( 'ipob_refresh_data_cron', 'ipob_refresh_all_live_data' );

/** Make sure the recurring event is scheduled (checked cheaply on every load; does nothing once it's already set). */
function ipob_ensure_cron_scheduled() {
	if ( ! wp_next_scheduled( 'ipob_refresh_data_cron' ) ) {
		wp_schedule_event( time(), 'ipob_15min', 'ipob_refresh_data_cron' );
	}
}
add_action( 'wp', 'ipob_ensure_cron_scheduled' );

/**
 * Pre-warm every cache once, immediately, the moment the theme is activated
 * — so the very first visitor after setup doesn't have to be the one who
 * pays for a fully cold cache. This one call can take a little while, but
 * it happens during setup, not during a visitor's page load.
 */
add_action( 'after_switch_theme', 'ipob_refresh_all_live_data' );

/** Clean up the scheduled event if this theme is ever switched away from. */
function ipob_clear_scheduled_cron() {
	$timestamp = wp_next_scheduled( 'ipob_refresh_data_cron' );
	if ( $timestamp ) {
		wp_unschedule_event( $timestamp, 'ipob_refresh_data_cron' );
	}
}
add_action( 'switch_theme', 'ipob_clear_scheduled_cron' );
