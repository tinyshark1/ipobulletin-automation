<?php
/**
 * Privacy-friendly engagement signals and win-back (ipob-mail 1.5.0).
 *
 *  /email/c/?u=<target>&r=<rid>&c=<campaign>&s=<sig>   signed click redirect: records "active" for the reader, then 302
 *  /email/o/?r=<rid>&c=<campaign>&s=<sig>              1×1 open pixel (approximate: images are often blocked or prefetched)
 *  /email/keep/?e=…&t=…                                 "Keep me subscribed": one click, un-pauses and records activity
 *
 * rid = first 24 hex chars of the SHA-256 hash of the address (never the address). Stored per reader: only the time of
 * the last open / click. Counters per day and email type (no reader ids) feed the weekly metrics. Links are signed
 * with the mail secret, so the redirect can't be used to send people elsewhere.
 *
 * Win-back: the pipeline (tools/winback.py) records who got the "Still want these?" email; a reader with no open, click
 * or Keep within 14 days of it can be paused: inactive and reversible (Keep link, "Subscribe again"), never deleted.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_OPT_ACTIVITY  = 'ipob_mail_activity';
const IPOB_MAIL_OPT_STATS     = 'ipob_mail_stats';
const IPOB_MAIL_OPT_WINBACK   = 'ipob_mail_winback';
const IPOB_MAIL_WINBACK_GRACE = 14;          // days after the win-back email before a pause is allowed
const IPOB_MAIL_STATS_DAYS    = 400;

function ipob_mail_rid( $email ) {
	return substr( ipob_mail_hash( $email ), 0, 24 );
}

function ipob_mail_track_sig( $parts ) {
	return substr( hash_hmac( 'sha256', 'ipob-track:' . implode( '|', $parts ), ipob_mail_secret() ), 0, 20 );
}

/** array( 'since' => first tracked time, 'last' => array( rid => unix time ) ) */
function ipob_mail_activity() {
	$a = get_option( IPOB_MAIL_OPT_ACTIVITY, array() );
	$a = is_array( $a ) ? $a : array();
	return array( 'since' => (int) ( $a['since'] ?? 0 ), 'last' => is_array( $a['last'] ?? null ) ? $a['last'] : array() );
}

function ipob_mail_touch( $rid, $now = null ) {
	if ( ! preg_match( '/^[0-9a-f]{24}$/', (string) $rid ) ) {
		return;
	}
	$now = $now ?? time();
	$a   = ipob_mail_activity();
	if ( ( $a['last'][ $rid ] ?? 0 ) >= $now - 60 ) {      // at most one write a minute per reader
		return;
	}
	$a['since']       = $a['since'] ?: $now;
	$a['last'][ $rid ] = $now;
	update_option( IPOB_MAIL_OPT_ACTIVITY, $a, false );
	$w       = ipob_mail_winback();
	$changed = false;
	foreach ( array( 'sent', 'paused' ) as $k ) {             // any sign of life ends a win-back / pause
		foreach ( array_keys( $w[ $k ] ) as $hash ) {
			if ( 0 === strpos( $hash, $rid ) ) {
				unset( $w[ $k ][ $hash ] );
				$changed = true;
			}
		}
	}
	if ( $changed ) {
		update_option( IPOB_MAIL_OPT_WINBACK, $w, false );
	}
}

/** Email type from a campaign ("brief-2026-10-01" → brief, "welcome-day2" → welcome). */
function ipob_mail_campaign_kind( $campaign ) {
	$c = strtolower( (string) $campaign );
	foreach ( array( 'weekly', 'brief', 'ipo-alert', 'welcome', 'winback', 'alert' ) as $k ) {
		if ( false !== strpos( $c, $k ) ) {
			return $k;
		}
	}
	return 'other';
}

function ipob_mail_count( $what, $campaign, $n = 1 ) {
	ipob_mail_count_key( $what, ipob_mail_campaign_kind( $campaign ), $n );
}

/** Adds $n to today's counter stats[day][what][key] (no reader ids). */
function ipob_mail_count_key( $what, $kind, $n = 1 ) {
	$stats = get_option( IPOB_MAIL_OPT_STATS, array() );
	$stats = is_array( $stats ) ? $stats : array();
	$day   = wp_date( 'Y-m-d' );
	$stats[ $day ][ $what ][ $kind ] = ( $stats[ $day ][ $what ][ $kind ] ?? 0 ) + $n;
	if ( count( $stats ) > IPOB_MAIL_STATS_DAYS ) {
		ksort( $stats );
		$stats = array_slice( $stats, -IPOB_MAIL_STATS_DAYS, null, true );
	}
	update_option( IPOB_MAIL_OPT_STATS, $stats, false );
}

/** Counts a click / open once per reader, email type and day as well (u_clicks / u_opens), for the weekly rates. */
function ipob_mail_count_unique( $what, $rid, $campaign ) {
	ipob_mail_count( $what, $campaign );
	$key = 'ipob_u_' . substr( md5( $what . '|' . $rid . '|' . ipob_mail_campaign_kind( $campaign ) . '|' . wp_date( 'Y-m-d' ) ), 0, 24 );
	if ( preg_match( '/^[0-9a-f]{24}$/', (string) $rid ) && ! get_transient( $key ) ) {
		set_transient( $key, 1, 2 * DAY_IN_SECONDS );
		ipob_mail_count( 'u_' . $what, $campaign );
	}
}

/** array( 'sent' => array( hash => time ), 'paused' => array( hash => time ) ) */
function ipob_mail_winback() {
	$w = get_option( IPOB_MAIL_OPT_WINBACK, array() );
	$w = is_array( $w ) ? $w : array();
	return array(
		'sent'   => is_array( $w['sent'] ?? null ) ? $w['sent'] : array(),
		'paused' => is_array( $w['paused'] ?? null ) ? $w['paused'] : array(),
	);
}

function ipob_mail_paused_hashes() {
	return array_keys( ipob_mail_winback()['paused'] );
}

function ipob_mail_unpause( $email ) {
	$w    = ipob_mail_winback();
	$hash = ipob_mail_hash( $email );
	unset( $w['paused'][ $hash ], $w['sent'][ $hash ] );
	update_option( IPOB_MAIL_OPT_WINBACK, $w, false );
}

/** Applies win-back reports from the pipeline. Pauses only readers mailed >= 14 days ago with no activity since. */
function ipob_mail_winback_update( $body, $now = null ) {
	$now     = $now ?? time();
	$w       = ipob_mail_winback();
	$act     = ipob_mail_activity()['last'];
	$out     = array( 'sent' => 0, 'paused' => 0, 'refused' => 0 );
	$is_hash = function ( $h ) {
		return is_string( $h ) && preg_match( '/^[0-9a-f]{64}$/', $h );
	};
	foreach ( (array) ( $body['sent'] ?? array() ) as $h ) {
		if ( $is_hash( $h ) && ! isset( $w['sent'][ $h ] ) && ! isset( $w['paused'][ $h ] ) ) {
			$w['sent'][ $h ] = $now;
			$out['sent']++;
		}
	}
	foreach ( (array) ( $body['pause'] ?? array() ) as $h ) {
		$sent = $is_hash( $h ) ? (int) ( $w['sent'][ $h ] ?? 0 ) : 0;
		$last = $sent ? (int) ( $act[ substr( $h, 0, 24 ) ] ?? 0 ) : 0;
		if ( $sent && $sent <= $now - IPOB_MAIL_WINBACK_GRACE * DAY_IN_SECONDS && $last < $sent ) {
			$w['paused'][ $h ] = $now;
			unset( $w['sent'][ $h ] );
			$out['paused']++;
		} else {
			$out['refused']++;
		}
	}
	update_option( IPOB_MAIL_OPT_WINBACK, $w, false );
	return $out + array( 'awaiting' => count( $w['sent'] ), 'paused_total' => count( $w['paused'] ) );
}

// ---- front end ---------------------------------------------------------------------------------------------------
add_action( 'parse_request', function ( $wp ) {
	$path = trim( (string) $wp->request, '/' );
	if ( ! in_array( $path, array( 'email/c', 'email/o', 'email/keep' ), true ) ) {
		return;
	}
	nocache_headers();
	header( 'X-Robots-Tag: noindex, nofollow' );
	header( 'Referrer-Policy: no-referrer' );
	do_action( 'litespeed_control_set_nocache', 'ipob-mail tracking' );
	// phpcs:disable WordPress.Security.NonceVerification -- signed links from our emails
	$rid  = isset( $_GET['r'] ) ? sanitize_key( wp_unslash( $_GET['r'] ) ) : '';
	$camp = isset( $_GET['c'] ) ? substr( sanitize_key( wp_unslash( $_GET['c'] ) ), 0, 60 ) : '';
	$sig  = isset( $_GET['s'] ) ? sanitize_key( wp_unslash( $_GET['s'] ) ) : '';

	if ( 'email/c' === $path ) {
		$u      = isset( $_GET['u'] ) ? (string) wp_unslash( $_GET['u'] ) : '';
		$b64    = strtr( $u, '-_', '+/' );
		$target = (string) base64_decode( $b64 . str_repeat( '=', ( 4 - strlen( $b64 ) % 4 ) % 4 ), true );
		$ok     = preg_match( '#^https?://#i', $target ) && hash_equals( ipob_mail_track_sig( array( 'c', $u, $rid, $camp ) ), $sig );
		if ( ! $ok ) {
			wp_safe_redirect( home_url( '/' ), 302 );         // unsigned or tampered: never an open redirect
			exit;
		}
		ipob_mail_touch( $rid );
		ipob_mail_count_unique( 'clicks', $rid, $camp );
		wp_redirect( esc_url_raw( $target ), 302 );  // phpcs:ignore WordPress.Security.SafeRedirect -- target signed by us
		exit;
	}
	if ( 'email/o' === $path ) {
		if ( hash_equals( ipob_mail_track_sig( array( 'o', $rid, $camp ) ), $sig ) ) {
			ipob_mail_touch( $rid );
			ipob_mail_count_unique( 'opens', $rid, $camp );
		}
		header( 'Content-Type: image/gif' );
		echo base64_decode( 'R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7' ); // phpcs:ignore WordPress.Security.EscapeOutput
		exit;
	}
	// keep
	$e     = isset( $_GET['e'] ) ? sanitize_text_field( wp_unslash( $_GET['e'] ) ) : '';
	$t     = isset( $_GET['t'] ) ? sanitize_text_field( wp_unslash( $_GET['t'] ) ) : '';
	// phpcs:enable
	$email = ipob_mail_verify( $e, $t );
	if ( ! $email ) {
		ipob_mail_page( 400, 'Link not recognised', '<p>This link is incomplete. Use the button in the latest email, or the Manage preferences link in any email.</p>' );
	}
	ipob_mail_unpause( $email );
	ipob_mail_touch( ipob_mail_rid( $email ) );
	ipob_mail_count( 'keeps', 'winback' );
	ipob_mail_page( 200, 'You are staying subscribed', '<p>Thanks. <strong>' . esc_html( ipob_mail_mask( $email ) ) . '</strong> will keep getting IPO Bulletin emails.</p>'
		. '<p><a href="' . esc_url( ipob_mail_preferences_url( $email ) ) . '">Choose which emails you get</a></p>' );
}, 0 );

// ---- REST (pipeline) -------------------------------------------------------------------------------------------
add_action( 'rest_api_init', function () {
	$reader = function () {
		return current_user_can( 'edit_posts' );
	};
	$writer = function () {
		return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
			&& current_user_can( 'edit_posts' );
	};
	register_rest_route( 'ipob/v1', '/mail-activity', array(
		'methods'             => 'GET',
		'permission_callback' => $reader,
		'callback'            => function () {
			$a = ipob_mail_activity();
			return array( 'since' => $a['since'], 'last' => (object) $a['last'] );
		},
	) );
	register_rest_route( 'ipob/v1', '/mail-stats', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => $reader,
			'callback'            => function () {
				$s = get_option( IPOB_MAIL_OPT_STATS, array() );
				return array(
					'days'         => (object) ( is_array( $s ) ? $s : array() ),
					'paused'       => count( ipob_mail_paused_hashes() ),
					'unsubscribed' => count( ipob_mail_suppressed() ),
					'bounced'      => count( ipob_mail_bounced_hashes() ),
					'brief_sent'   => (object) get_option( 'ipob_mail_brief_sent', array() ),
				);
			},
		),
		// The pipeline reports each live send run: { kind, sent, failed } (counts only).
		array(
			'methods'             => 'POST',
			'permission_callback' => $writer,
			'callback'            => function ( WP_REST_Request $r ) {
				$kind = sanitize_key( (string) $r['kind'] );
				foreach ( array( 'sent' => 'sends', 'failed' => 'send_failures' ) as $in => $what ) {
					$n = max( 0, min( 100000, (int) $r[ $in ] ) );
					if ( $n && $kind ) {
						ipob_mail_count( $what, $kind, $n );
					}
				}
				if ( 'brief' === $kind && (int) ( $r['sent'] ?? 0 ) > 0 ) {
					$sent_log = get_option( 'ipob_mail_brief_sent', array() );
					$sent_log = is_array( $sent_log ) ? $sent_log : array();
					$ist_date = sanitize_text_field( (string) ( $r['date'] ?? gmdate( 'Y-m-d', time() + 19800 ) ) );
					$sent_log[ $ist_date ] = array(
						'at'   => gmdate( 'Y-m-d H:i:s', time() + 19800 ) . ' IST',
						'sent' => (int) $r['sent'],
					);
					update_option( 'ipob_mail_brief_sent', $sent_log, false );
				}
				return array( 'ok' => true );
			},
		),
	) );
	register_rest_route( 'ipob/v1', '/mail-winback', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => $reader,
			'callback'            => function () {
				$w = ipob_mail_winback();
				return array( 'sent' => (object) $w['sent'], 'paused' => (object) $w['paused'], 'grace_days' => IPOB_MAIL_WINBACK_GRACE );
			},
		),
		array(
			'methods'             => 'POST',
			'permission_callback' => $writer,
			'callback'            => function ( WP_REST_Request $r ) {
				$body = $r->get_json_params();
				return ipob_mail_winback_update( is_array( $body ) ? $body : array() );
			},
		),
	) );
}, 100 );
