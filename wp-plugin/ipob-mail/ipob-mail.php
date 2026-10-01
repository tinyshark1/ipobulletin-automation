<?php
/**
 * Plugin Name: IPO Bulletin Mail
 * Description: Unsubscribe (incl. RFC 8058 one-click) and email preferences for IPO Bulletin subscriber emails, and a stop on the theme's per-post "[IPO Bulletin Alert]" emails.
 * Version: 1.0.0
 * Requires at least: 6.2
 * Requires PHP: 7.4
 * Author: Team IPO Bulletin
 * License: GPL-2.0-or-later
 * Text Domain: ipob-mail
 *
 * wp-config.php:
 *   define( 'IPOB_MAIL_SECRET', '…' );            // same value as the GitHub secret MAIL_LINK_SECRET (required)
 *   define( 'IPOB_MAIL_THEME_ALERTS', false );     // true re-enables the theme's per-post alert emails (not recommended)
 *
 * Unsubscribed addresses are stored only as SHA-256 hashes (option ipob_mail_suppressed). Addresses are never logged.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_VERSION       = '1.0.0';
const IPOB_MAIL_ALERT_PREFIX  = '[IPO Bulletin Alert]';
const IPOB_MAIL_OPT_SUPPRESS  = 'ipob_mail_suppressed';
const IPOB_MAIL_OPT_BLOCKED   = 'ipob_mail_blocked_alerts';
const IPOB_MAIL_GRIEVANCE     = 'grievance@ipobulletin.com';

function ipob_mail_secret() {
	return defined( 'IPOB_MAIL_SECRET' ) ? (string) IPOB_MAIL_SECRET : '';
}

function ipob_mail_theme_alerts_allowed() {
	return defined( 'IPOB_MAIL_THEME_ALERTS' ) && IPOB_MAIL_THEME_ALERTS;
}

function ipob_mail_normalise( $email ) {
	return strtolower( trim( (string) $email ) );
}

/** Same as mailer/links.py token(): first 32 hex chars of HMAC-SHA256(secret, "ipob-mail:" + email). */
function ipob_mail_token( $email ) {
	return substr( hash_hmac( 'sha256', 'ipob-mail:' . ipob_mail_normalise( $email ), ipob_mail_secret() ), 0, 32 );
}

function ipob_mail_hash( $email ) {
	return hash( 'sha256', ipob_mail_normalise( $email ) );
}

/** Verified address from ?e=<base64url>&t=<token>, else null. */
function ipob_mail_verify( $e, $t ) {
	if ( '' === ipob_mail_secret() || ! is_string( $e ) || ! is_string( $t ) || ! preg_match( '/^[0-9a-f]{32}$/', $t ) ) {
		return null;
	}
	$b64   = strtr( $e, '-_', '+/' );
	$email = base64_decode( $b64 . str_repeat( '=', ( 4 - strlen( $b64 ) % 4 ) % 4 ), true );
	if ( ! $email || ! is_email( $email ) ) {
		return null;
	}
	return hash_equals( ipob_mail_token( $email ), $t ) ? ipob_mail_normalise( $email ) : null;
}

function ipob_mail_suppressed() {
	$list = get_option( IPOB_MAIL_OPT_SUPPRESS, array() );
	return is_array( $list ) ? $list : array();
}

function ipob_mail_is_suppressed( $email ) {
	return isset( ipob_mail_suppressed()[ ipob_mail_hash( $email ) ] );
}

function ipob_mail_set_suppressed( $email, $suppressed ) {
	$list = ipob_mail_suppressed();
	$hash = ipob_mail_hash( $email );
	if ( $suppressed ) {
		$list[ $hash ] = time();
	} else {
		unset( $list[ $hash ] );
	}
	update_option( IPOB_MAIL_OPT_SUPPRESS, $list, false );
	/** Lets the theme (or a later version of this plugin) drop or restore the address in its own list. */
	do_action( $suppressed ? 'ipob_mail_unsubscribed' : 'ipob_mail_resubscribed', $email );
}

/** r***@example.com, so the page confirms which address without echoing it in full. */
function ipob_mail_mask( $email ) {
	list( $local, $domain ) = array_pad( explode( '@', $email, 2 ), 2, '' );
	return substr( $local, 0, 1 ) . str_repeat( '*', max( 3, strlen( $local ) - 1 ) ) . '@' . $domain;
}

// ---- /email/unsubscribe/ and /email/preferences/ ----------------------------------------------------------
add_action( 'parse_request', function ( $wp ) {
	$path = trim( (string) $wp->request, '/' );
	if ( 'email/unsubscribe' !== $path && 'email/preferences' !== $path ) {
		return;
	}
	nocache_headers();
	header( 'X-Robots-Tag: noindex, nofollow' );
	do_action( 'litespeed_control_set_nocache', 'ipob-mail personal link' );

	$e      = isset( $_GET['e'] ) ? sanitize_text_field( wp_unslash( $_GET['e'] ) ) : '';
	$t      = isset( $_GET['t'] ) ? sanitize_text_field( wp_unslash( $_GET['t'] ) ) : '';
	$email  = ipob_mail_verify( $e, $t );
	$post   = 'POST' === ( $_SERVER['REQUEST_METHOD'] ?? 'GET' );
	$action = $post && isset( $_POST['ipob_action'] ) ? sanitize_key( wp_unslash( $_POST['ipob_action'] ) ) : '';
	$self   = home_url( '/' . $path . '/' ) . '?' . http_build_query( array( 'e' => $e, 't' => $t ) );

	if ( ! $email ) {
		ipob_mail_page( 400, 'Link not recognised', '<p>This link is incomplete or has expired. Use the Unsubscribe link in the latest email, or write to <a href="mailto:' . IPOB_MAIL_GRIEVANCE . '">' . IPOB_MAIL_GRIEVANCE . '</a> and we will remove you.</p>' );
	}

	// RFC 8058 one-click: mail clients POST "List-Unsubscribe=One-Click" to the List-Unsubscribe URL.
	$one_click = $post && isset( $_POST['List-Unsubscribe'] ) && 'One-Click' === wp_unslash( $_POST['List-Unsubscribe'] );
	if ( 'email/unsubscribe' === $path && $post && ( $one_click || 'unsubscribe' === $action ) ) {
		ipob_mail_set_suppressed( $email, true );
		if ( $one_click ) {
			status_header( 200 );
			header( 'Content-Type: text/plain; charset=utf-8' );
			echo 'Unsubscribed';
			exit;
		}
	} elseif ( $post && 'resubscribe' === $action ) {
		ipob_mail_set_suppressed( $email, false );
	} elseif ( $post && 'unsubscribe' === $action ) {
		ipob_mail_set_suppressed( $email, true );
	}

	$masked = esc_html( ipob_mail_mask( $email ) );
	$off    = ipob_mail_is_suppressed( $email );
	$button = function ( $action, $label ) use ( $self ) {
		return '<form method="post" action="' . esc_url( $self ) . '"><input type="hidden" name="ipob_action" value="' . esc_attr( $action ) . '"><button type="submit">' . esc_html( $label ) . '</button></form>';
	};
	if ( 'email/unsubscribe' === $path && ! $off ) {
		ipob_mail_page( 200, 'Unsubscribe', '<p>Stop all IPO Bulletin emails to <strong>' . $masked . '</strong>?</p>' . $button( 'unsubscribe', 'Unsubscribe' ) );
	}
	if ( $off ) {
		ipob_mail_page( 200, 'You are unsubscribed', '<p><strong>' . $masked . '</strong> will not receive IPO Bulletin emails any more. It can take up to a day for emails already queued to stop.</p>' . $button( 'resubscribe', 'Subscribe again' ) );
	}
	ipob_mail_page( 200, 'Email preferences', '<p><strong>' . $masked . '</strong> is subscribed to the IPO Bulletin <strong>Morning Brief</strong>, one email a day at about 07:30 IST.</p><p>More choices (instant alerts for IPO openings, allotment and listing day; a Sunday weekly roundup) are coming soon.</p>' . $button( 'unsubscribe', 'Unsubscribe from all emails' ) );
}, 0 );

function ipob_mail_page( $status, $title, $body_html ) {
	status_header( $status );
	header( 'Content-Type: text/html; charset=utf-8' );
	$home = esc_url( home_url( '/' ) );
	echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="color-scheme" content="light dark">'
		. '<title>' . esc_html( $title ) . ' · IPO Bulletin</title><style>'
		. ':root{--bg:#f1f5f9;--card:#fff;--tx:#0f172a;--mu:#475569;--ln:#0369a1;--bd:#e2e8f0}'
		. '@media (prefers-color-scheme:dark){:root{--bg:#0b1220;--card:#111a2e;--tx:#e2e8f0;--mu:#94a3b8;--ln:#7dd3fc;--bd:#1e293b}}'
		. 'body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}'
		. 'main{max-width:560px;margin:40px auto;padding:24px 16px}.card{background:var(--card);border:1px solid var(--bd);border-top:4px solid #0ea5e9;border-radius:8px;padding:24px}'
		. 'h1{font-size:22px;margin:0 0 12px}a{color:var(--ln)}button{font:inherit;font-weight:600;padding:10px 18px;border:0;border-radius:6px;background:#0369a1;color:#fff;cursor:pointer}'
		. 'button:focus-visible{outline:3px solid #7dd3fc;outline-offset:2px}footer{color:var(--mu);font-size:13px;margin-top:16px}'
		. '</style></head><body><main><div class="card"><h1>' . esc_html( $title ) . '</h1>' . $body_html . '</div>'
		. '<footer>Team IPO Bulletin · Kenduadih, Dhanbad, Jharkhand 828116 · <a href="mailto:' . IPOB_MAIL_GRIEVANCE . '">' . IPOB_MAIL_GRIEVANCE . '</a> · <a href="' . $home . '">ipobulletin.com</a></footer>'
		. '</main></body></html>';
	exit;
}

// ---- REST ---------------------------------------------------------------------------------------------------
add_action( 'rest_api_init', function () {
	register_rest_route(
		'ipob/v1',
		'/mail-suppressions',
		array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
			'callback'            => function () {
				$hashes = array_keys( ipob_mail_suppressed() );
				return new WP_REST_Response( array( 'hashes' => $hashes, 'count' => count( $hashes ) ), 200 );
			},
		)
	);
	register_rest_route(
		'ipob/v1',
		'/mail-status',
		array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
			'callback'            => function () {
				return array(
					'version'              => IPOB_MAIL_VERSION,
					'secret_configured'    => '' !== ipob_mail_secret(),
					'theme_alerts_allowed' => ipob_mail_theme_alerts_allowed(),
					'blocked_alerts'       => (int) get_option( IPOB_MAIL_OPT_BLOCKED, 0 ),
					'unsubscribed'         => count( ipob_mail_suppressed() ),
				);
			},
		)
	);
	// Replace the theme's per-post broadcast endpoint (late priority + override) so an old pipeline build
	// calling it cannot trigger a burst of emails.
	if ( ! ipob_mail_theme_alerts_allowed() ) {
		register_rest_route(
			'ipob/v1',
			'/notify-subscribers',
			array(
				'methods'             => 'POST',
				'permission_callback' => function () {
					return current_user_can( 'edit_posts' );
				},
				'callback'            => function () {
					return array( 'message' => 'Per-post subscriber emails are off (ipob-mail).', 'sent' => 0 );
				},
			),
			true
		);
	}
}, 100 );

// Belt and braces: drop the theme's per-post alert emails wherever they are sent from.
add_filter( 'pre_wp_mail', function ( $return, $atts ) {
	if ( null !== $return || ipob_mail_theme_alerts_allowed() ) {
		return $return;
	}
	$subject = isset( $atts['subject'] ) ? (string) $atts['subject'] : '';
	if ( 0 === strpos( ltrim( $subject ), IPOB_MAIL_ALERT_PREFIX ) ) {
		update_option( IPOB_MAIL_OPT_BLOCKED, (int) get_option( IPOB_MAIL_OPT_BLOCKED, 0 ) + 1, false );
		return false;
	}
	return $return;
}, 10, 2 );
