<?php
/**
 * Plugin Name: IPO Bulletin Mail
 * Description: Unsubscribe (incl. RFC 8058 one-click), email preferences (Morning Brief, IPO alerts, weekly roundup), "Follow this IPO" (double opt-in), welcome-series state and instant Day-0 welcome, signed click / open signals and win-back pause, forward-to-a-friend referral counts, weekly email metrics, bounce suppression and alert send log for IPO Bulletin subscriber emails, and a stop on the theme's per-post "[IPO Bulletin Alert]" emails.
 * Version: 2.0.4
 * Requires at least: 6.2
 * Requires PHP: 7.4
 * Author: Team IPO Bulletin
 * License: GPL-2.0-or-later
 * Text Domain: ipob-mail
 *
 * wp-config.php:
 *   Nothing is required. The link-signing secret is generated on first use (64 random characters, stored in the
 *   non-autoloaded option ipob_mail_secret) and handed to the publishing pipeline over an authenticated REST
 *   call (GET /wp-json/ipob/v1/mail-secret, application password + publish_posts). Optional override:
 *   define( 'IPOB_MAIL_SECRET', '…' );            // then also set the same value as GitHub secret MAIL_LINK_SECRET
 *   define( 'IPOB_MAIL_THEME_ALERTS', false );     // true re-enables the theme's per-post alert emails (not recommended)
 *
 * Unsubscribed and bounced addresses are stored only as SHA-256 hashes (options ipob_mail_suppressed and
 * ipob_mail_bounces). Addresses are never logged.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_VERSION       = '2.0.4';
const IPOB_MAIL_ALERT_PREFIX  = '[IPO Bulletin Alert]';
const IPOB_MAIL_OPT_SUPPRESS  = 'ipob_mail_suppressed';
const IPOB_MAIL_OPT_BLOCKED   = 'ipob_mail_blocked_alerts';
const IPOB_MAIL_GRIEVANCE     = 'grievance@ipobulletin.com';
const IPOB_MAIL_OPT_PREFS     = 'ipob_mail_prefs';
const IPOB_MAIL_OPT_ALERT_LOG = 'ipob_mail_alert_log';
const IPOB_MAIL_ALERTS_PER_DAY = 3;
const IPOB_MAIL_OPT_BOUNCES   = 'ipob_mail_bounces';
const IPOB_MAIL_SOFT_LIMIT    = 3;     // soft bounces (4.x.x) ...
const IPOB_MAIL_SOFT_DAYS     = 30;    // ... within this many days make an address inactive
const IPOB_MAIL_SEEN_MAX      = 5000;  // processed bounce ids kept, so a re-read message is never counted twice

/** Email kinds a reader can choose. Defaults apply to everyone who has never saved preferences. */
function ipob_mail_kinds() {
	return array(
		'brief'  => array( 'label' => 'Morning Brief', 'help' => 'One email a day at about 07:30 IST: today on Dalal Street, GMP snapshot and top stories.', 'default' => true ),
		'alerts' => array( 'label' => 'IPO alerts', 'help' => 'Short alerts when an IPO opens, when allotment is out and on listing day. At most ' . IPOB_MAIL_ALERTS_PER_DAY . ' a day.', 'default' => false ),
		'weekly' => array( 'label' => 'Sunday roundup', 'help' => 'The week\'s most important IPO stories, every Sunday morning.', 'default' => false ),
	);
}

const IPOB_MAIL_OPT_SECRET    = 'ipob_mail_secret';

/** Link-signing secret: the IPOB_MAIL_SECRET constant if set, else the generated option (created on first use). */
function ipob_mail_secret() {
	if ( defined( 'IPOB_MAIL_SECRET' ) && '' !== (string) IPOB_MAIL_SECRET ) {
		return (string) IPOB_MAIL_SECRET;
	}
	$secret = (string) get_option( IPOB_MAIL_OPT_SECRET, '' );
	if ( strlen( $secret ) < 32 ) {
		$secret = ipob_mail_generate_secret();
	}
	return $secret;
}

/** Creates the secret once (non-autoloaded, so it is never loaded on ordinary page views). */
function ipob_mail_generate_secret() {
	$secret = bin2hex( random_bytes( 32 ) );
	if ( ! add_option( IPOB_MAIL_OPT_SECRET, $secret, '', false ) ) {     // exists (e.g. a race): keep the stored one
		$stored = (string) get_option( IPOB_MAIL_OPT_SECRET, '' );
		if ( strlen( $stored ) >= 32 ) {
			return $stored;
		}
		update_option( IPOB_MAIL_OPT_SECRET, $secret, false );
	}
	return $secret;
}

function ipob_mail_secret_source() {
	return defined( 'IPOB_MAIL_SECRET' ) && '' !== (string) IPOB_MAIL_SECRET ? 'constant' : 'option';
}

register_activation_hook( __FILE__, 'ipob_mail_secret' );

/**
 * Who may read the secret over REST: requests authenticated with an application password (the pipeline's,
 * never a browser cookie session) by a user who can publish posts (filter ipob_mail_secret_capability).
 */
function ipob_mail_can_read_secret() {
	$cap = apply_filters( 'ipob_mail_secret_capability', 'publish_posts' );
	return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
		&& current_user_can( $cap );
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
	$was  = isset( $list[ $hash ] );
	if ( $suppressed ) {
		$list[ $hash ] = time();
	} else {
		unset( $list[ $hash ] );
	}
	update_option( IPOB_MAIL_OPT_SUPPRESS, $list, false );
	if ( $suppressed && ! $was && function_exists( 'ipob_mail_count_key' ) ) {
		ipob_mail_count_key( 'unsubscribes', 'all' );          // daily count for the weekly metrics (no address)
	}
	if ( ! $suppressed ) {
		ipob_mail_clear_bounces( $email );                 // the reader asked to get emails again from a working inbox
		ipob_mail_unpause( $email );
	}
	/** Lets the theme (or a later version of this plugin) drop or restore the address in its own list. */
	do_action( $suppressed ? 'ipob_mail_unsubscribed' : 'ipob_mail_resubscribed', $email );
}

// ---- bounces ----------------------------------------------------------------------------------------------
// Fed by the pipeline (tools/process_bounces.py reads the news@ / alerts@ mailboxes over IMAP) as SHA-256 hashes:
// a hard bounce (5.x.x) makes an address inactive at once; soft bounces (4.x.x) only count, and
// IPOB_MAIL_SOFT_LIMIT of them within IPOB_MAIL_SOFT_DAYS make it inactive. Inactive hashes are part of
// /mail-suppressions, so the Morning Brief, IPO alerts and Sunday roundup all skip them.

/** array( 'list' => array( hash => array( 'hard' => ts, 'soft' => array( ts ), 'inactive' => ts ) ), 'seen' => array( id => ts ) ) */
function ipob_mail_bounces() {
	$b = get_option( IPOB_MAIL_OPT_BOUNCES, array() );
	$b = is_array( $b ) ? $b : array();
	return array(
		'list' => is_array( $b['list'] ?? null ) ? $b['list'] : array(),
		'seen' => is_array( $b['seen'] ?? null ) ? $b['seen'] : array(),
	);
}

function ipob_mail_bounced_hashes( $bounces = null ) {
	$bounces = $bounces ?? ipob_mail_bounces();
	return array_keys( array_filter( $bounces['list'], function ( $row ) {
		return ! empty( $row['inactive'] );
	} ) );
}

function ipob_mail_clear_bounces( $email ) {
	$b    = ipob_mail_bounces();
	$hash = ipob_mail_hash( $email );
	if ( isset( $b['list'][ $hash ] ) ) {
		unset( $b['list'][ $hash ] );
		update_option( IPOB_MAIL_OPT_BOUNCES, $b, false );
	}
}

/**
 * Applies bounce reports: each array( 'hash' => sha256 hex, 'type' => 'hard'|'soft', 'at' => unix time,
 * 'id' => 32 hex, unique per bounce message and recipient ). Reports already seen are ignored.
 * $dry_run computes the outcome without saving. Returns counts only.
 */
function ipob_mail_apply_bounces( $reports, $dry_run = false, $now = null ) {
	$now   = $now ?? time();
	$b     = ipob_mail_bounces();
	$floor = $now - IPOB_MAIL_SOFT_DAYS * DAY_IN_SECONDS;
	$stats = array( 'received' => 0, 'invalid' => 0, 'duplicates' => 0, 'hard' => 0, 'soft' => 0, 'newly_inactive' => 0 );
	foreach ( (array) $reports as $r ) {
		$stats['received']++;
		$hash = is_array( $r ) ? strtolower( (string) ( $r['hash'] ?? '' ) ) : '';
		$type = is_array( $r ) ? (string) ( $r['type'] ?? '' ) : '';
		$id   = is_array( $r ) ? strtolower( (string) ( $r['id'] ?? '' ) ) : '';
		if ( ! preg_match( '/^[0-9a-f]{64}$/', $hash ) || ! in_array( $type, array( 'hard', 'soft' ), true ) || ! preg_match( '/^[0-9a-f]{32}$/', $id ) ) {
			$stats['invalid']++;
			continue;
		}
		if ( isset( $b['seen'][ $id ] ) ) {
			$stats['duplicates']++;
			continue;
		}
		$at                = min( $now, max( 0, (int) ( $r['at'] ?? $now ) ) );
		$b['seen'][ $id ]  = $now;
		$row               = $b['list'][ $hash ] ?? array( 'hard' => 0, 'soft' => array(), 'inactive' => 0 );
		$was_inactive      = ! empty( $row['inactive'] );
		$stats[ $type ]++;
		if ( 'hard' === $type ) {
			$row['hard']     = max( (int) $row['hard'], $at );
			$row['inactive'] = $row['inactive'] ?: $now;
		} else {
			$soft   = array_filter( array_map( 'intval', (array) $row['soft'] ), function ( $t ) use ( $floor ) {
				return $t >= $floor;
			} );
			if ( $at >= $floor ) {
				$soft[] = $at;
			}
			sort( $soft );
			$row['soft'] = array_values( array_slice( $soft, -10 ) );
			if ( count( $row['soft'] ) >= IPOB_MAIL_SOFT_LIMIT ) {
				$row['inactive'] = $row['inactive'] ?: $now;
			}
		}
		if ( ! $was_inactive && ! empty( $row['inactive'] ) ) {
			$stats['newly_inactive']++;
		}
		$b['list'][ $hash ] = $row;
	}
	if ( count( $b['seen'] ) > IPOB_MAIL_SEEN_MAX ) {
		asort( $b['seen'] );
		$b['seen'] = array_slice( $b['seen'], -IPOB_MAIL_SEEN_MAX, null, true );
	}
	if ( ! $dry_run ) {
		update_option( IPOB_MAIL_OPT_BOUNCES, $b, false );
		foreach ( array( 'hard', 'soft' ) as $t ) {
			if ( $stats[ $t ] && function_exists( 'ipob_mail_count_key' ) ) {
				ipob_mail_count_key( 'bounces', $t, $stats[ $t ] );
			}
		}
	}
	$stats['inactive_total'] = count( ipob_mail_bounced_hashes( $b ) );
	$stats['dry_run']        = (bool) $dry_run;
	return $stats;
}

/** Bounce reports are written only by the pipeline: application password + edit_posts. */
function ipob_mail_can_write_bounces() {
	return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
		&& current_user_can( 'edit_posts' );
}

function ipob_mail_all_prefs() {
	$all = get_option( IPOB_MAIL_OPT_PREFS, array() );
	return is_array( $all ) ? $all : array();
}

/** Which IPOs the general IPO alerts cover (followed IPOs always alert, whatever the board). */
function ipob_mail_boards() {
	return array( 'all' => 'Mainboard and SME', 'mainboard' => 'Mainboard only', 'sme' => 'SME only' );
}

/** array( kind => bool, 'board' => all|mainboard|sme ) for one address, with defaults for anything never saved. */
function ipob_mail_get_prefs( $email ) {
	$saved = ipob_mail_all_prefs()[ ipob_mail_hash( $email ) ] ?? array();
	$out   = array();
	foreach ( ipob_mail_kinds() as $kind => $cfg ) {
		$out[ $kind ] = isset( $saved[ $kind ] ) ? (bool) $saved[ $kind ] : $cfg['default'];
	}
	$out['board'] = isset( ipob_mail_boards()[ $saved['board'] ?? '' ] ) ? $saved['board'] : 'all';
	return $out;
}

function ipob_mail_save_prefs( $email, $prefs, $board = 'all' ) {
	$all  = ipob_mail_all_prefs();
	$hash = ipob_mail_hash( $email );
	$row  = array();
	foreach ( array_keys( ipob_mail_kinds() ) as $kind ) {
		$row[ $kind ] = ! empty( $prefs[ $kind ] );
	}
	$row['board'] = isset( ipob_mail_boards()[ $board ] ) ? $board : 'all';
	$all[ $hash ] = $row;
	update_option( IPOB_MAIL_OPT_PREFS, $all, false );
}

/** r***@example.com, so the page confirms which address without echoing it in full. */
function ipob_mail_mask( $email ) {
	list( $local, $domain ) = array_pad( explode( '@', $email, 2 ), 2, '' );
	return substr( $local, 0, 1 ) . str_repeat( '*', max( 3, strlen( $local ) - 1 ) ) . '@' . $domain;
}

require_once __DIR__ . '/includes/follow.php';
require_once __DIR__ . '/includes/subscribe.php';   // newsletter sign-up, consent, double opt-in, /subscribers
require_once __DIR__ . '/includes/thanks.php';      // /email/thanks/ thank-you page
require_once __DIR__ . '/includes/data-use.php';    // /email/data-use/ Data Use Notice
require_once __DIR__ . '/includes/welcome.php';
require_once __DIR__ . '/includes/tracking.php';
require_once __DIR__ . '/includes/referral.php';
require_once __DIR__ . '/includes/instant-welcome.php';
require_once __DIR__ . '/includes/resubscribe.php';

// After an update (zip upload skips the activation hook) refresh rewrite rules once per new version.
add_action( 'init', function () {
	if ( get_option( 'ipob_mail_version' ) !== IPOB_MAIL_VERSION ) {
		flush_rewrite_rules( false );
		update_option( 'ipob_mail_version', IPOB_MAIL_VERSION, true );
	}
}, 99 );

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
	} elseif ( $post && 'save' === $action ) {
		$chosen = isset( $_POST['pref'] ) && is_array( $_POST['pref'] ) ? array_map( 'sanitize_key', wp_unslash( $_POST['pref'] ) ) : array();
		$board  = isset( $_POST['board'] ) ? sanitize_key( wp_unslash( $_POST['board'] ) ) : 'all';
		$keep   = isset( $_POST['follow'] ) && is_array( $_POST['follow'] ) ? array_map( 'sanitize_title', wp_unslash( $_POST['follow'] ) ) : array();
		ipob_mail_save_prefs( $email, array_fill_keys( $chosen, true ), $board );
		foreach ( array_keys( ipob_mail_get_follows( $email ) ) as $slug ) {
			if ( ! in_array( $slug, $keep, true ) ) {
				ipob_mail_set_follow( $email, $slug, false );   // unticked = unfollow
			}
		}
		if ( ! $chosen && ! ipob_mail_get_follows( $email ) ) {
			ipob_mail_set_suppressed( $email, true );          // nothing chosen = unsubscribe from everything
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
	$prefs  = ipob_mail_get_prefs( $email );
	$notice = 'save' === $action ? '<p class="ok" role="status">Saved. Your choices apply from the next email.</p>' : '';
	$rows   = '';
	foreach ( ipob_mail_kinds() as $kind => $cfg ) {
		$id    = 'ipob-pref-' . $kind;
		$rows .= '<div class="opt"><input type="checkbox" id="' . esc_attr( $id ) . '" name="pref[]" value="' . esc_attr( $kind ) . '"' . checked( $prefs[ $kind ], true, false ) . '>'
			. '<label for="' . esc_attr( $id ) . '"><strong>' . esc_html( $cfg['label'] ) . '</strong><span>' . esc_html( $cfg['help'] ) . '</span></label></div>';
	}
	$boards = '';
	foreach ( ipob_mail_boards() as $key => $label ) {
		$id      = 'ipob-board-' . $key;
		$boards .= '<div class="opt"><input type="radio" id="' . esc_attr( $id ) . '" name="board" value="' . esc_attr( $key ) . '"' . checked( $prefs['board'], $key, false ) . '>'
			. '<label for="' . esc_attr( $id ) . '"><strong>' . esc_html( $label ) . '</strong></label></div>';
	}
	$follows = '';
	foreach ( ipob_mail_get_follows( $email ) as $slug => $since ) {
		$id       = 'ipob-follow-' . $slug;
		$follows .= '<div class="opt"><input type="checkbox" id="' . esc_attr( $id ) . '" name="follow[]" value="' . esc_attr( $slug ) . '" checked>'
			. '<label for="' . esc_attr( $id ) . '"><strong>' . esc_html( ipob_mail_ipo_name( $slug ) ) . '</strong><span>Opens, allotment and listing day. Untick to unfollow.</span></label></div>';
	}
	$form = '<form method="post" action="' . esc_url( $self ) . '"><fieldset><legend>Emails for <strong>' . $masked . '</strong></legend>' . $rows
		. '</fieldset><fieldset><legend>IPO alerts cover</legend>' . $boards . '</fieldset>'
		. ( $follows ? '<fieldset><legend>IPOs you follow</legend>' . $follows . '</fieldset>' : '' )
		. '<input type="hidden" name="ipob_action" value="save"><button type="submit">Save preferences</button></form>';
	ipob_mail_page( 200, 'Email preferences', $notice . $form . '<p class="alt">Prefer no emails at all?</p>' . $button( 'unsubscribe', 'Unsubscribe from all emails' ) );
}, 0 );

function ipob_mail_page( $status, $title, $body_html, $no_referrer = true ) {
	global $wp_query;
	if ( is_object( $wp_query ) ) {
		$wp_query->is_404  = false;      // 2.0.4: the theme would otherwise title the tab "Page not found"
		$wp_query->is_home = false;
	}
	status_header( $status );
	if ( $no_referrer ) {
		header( 'Referrer-Policy: no-referrer' );   // these URLs carry a signed e/t or k/t key
	}
	header( 'Content-Type: text/html; charset=utf-8' );
	$home = esc_url( home_url( '/' ) );
	echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="color-scheme" content="light dark">'
		. '<title>' . esc_html( $title ) . ' - IPO Bulletin</title><style>'
		. ':root{--bg:#f1f5f9;--card:#fff;--tx:#0f172a;--mu:#475569;--ln:#0369a1;--bd:#e2e8f0}'
		. '@media (prefers-color-scheme:dark){:root{--bg:#0b1220;--card:#111a2e;--tx:#e2e8f0;--mu:#94a3b8;--ln:#7dd3fc;--bd:#1e293b}}'
		. 'body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}'
		. 'main{max-width:560px;margin:40px auto;padding:24px 16px}.card{background:var(--card);border:1px solid var(--bd);border-top:4px solid #0ea5e9;border-radius:8px;padding:24px}'
		. 'h1{font-size:22px;margin:0 0 12px}a{color:var(--ln)}button{font:inherit;font-weight:600;padding:10px 18px;border:0;border-radius:6px;background:#0369a1;color:#fff;cursor:pointer}'
		. 'button:focus-visible,input:focus-visible{outline:3px solid #7dd3fc;outline-offset:2px}'
		. 'fieldset{border:0;padding:0;margin:0 0 16px}legend{margin-bottom:8px}.opt{display:flex;gap:10px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--bd)}'
		. '.opt input{margin-top:5px;width:18px;height:18px}.opt label{display:grid;gap:2px;cursor:pointer}.opt span{color:var(--mu);font-size:14px}'
		. '.ok{background:#dcfce7;color:#14532d;padding:8px 12px;border-radius:6px}.alt{margin:24px 0 8px;color:var(--mu)}footer{color:var(--mu);font-size:13px;margin-top:16px}'
		. '</style></head><body><main><div class="card"><h1>' . esc_html( $title ) . '</h1>' . $body_html . '</div>'
		. '<footer>Team IPO Bulletin · Kenduadih, Dhanbad, Jharkhand 828116 · <a href="mailto:' . IPOB_MAIL_GRIEVANCE . '">' . IPOB_MAIL_GRIEVANCE . '</a> · <a href="' . $home . '">ipobulletin.com</a></footer>'
		. '</main></body></html>';
	exit;
}

/** Today's alert log (a new date starts a fresh log). */
function ipob_mail_alert_log( $date ) {
	$log = get_option( IPOB_MAIL_OPT_ALERT_LOG, array() );
	if ( ! is_array( $log ) || ( $log['date'] ?? '' ) !== $date ) {
		$log = array( 'date' => $date, 'events' => array(), 'counts' => array() );
	}
	$log['counts'] = is_array( $log['counts'] ?? null ) ? $log['counts'] : array();   // JSON: [] when empty
	$log['limit']  = IPOB_MAIL_ALERTS_PER_DAY;
	return $log;
}

function ipob_mail_secret_autoloaded() {
	global $wpdb;
	$autoload = $wpdb->get_var( $wpdb->prepare( "SELECT autoload FROM {$wpdb->options} WHERE option_name = %s", IPOB_MAIL_OPT_SECRET ) );
	return in_array( $autoload, array( 'yes', 'on', 'auto-on', 'auto' ), true );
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
				$unsubscribed = array_keys( ipob_mail_suppressed() );
				$bounced      = ipob_mail_bounced_hashes();
				$paused       = ipob_mail_paused_hashes();
				$hashes       = array_values( array_unique( array_merge( $unsubscribed, $bounced, $paused ) ) );
				return new WP_REST_Response(
					array( 'hashes' => $hashes, 'count' => count( $hashes ), 'unsubscribed' => count( $unsubscribed ), 'bounced' => count( $bounced ), 'paused' => count( $paused ) ),
					200
				);
			},
		)
	);
	register_rest_route(
		'ipob/v1',
		'/mail-prefs',
		array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
			'callback'            => function () {
				$defaults = array();
				foreach ( ipob_mail_kinds() as $kind => $cfg ) {
					$defaults[ $kind ] = $cfg['default'];
				}
				return array( 'defaults' => $defaults, 'prefs' => (object) ipob_mail_all_prefs() );
			},
		)
	);
	// Alert send log for the pipeline: which events went out today and how many alerts each reader got
	// (hashed), so re-runs never repeat an event and nobody gets more than IPOB_MAIL_ALERTS_PER_DAY.
	register_rest_route(
		'ipob/v1',
		'/mail-alert-log',
		array(
			array(
				'methods'             => 'GET',
				'permission_callback' => function () {
					return current_user_can( 'edit_posts' );
				},
				'args'                => array( 'date' => array( 'required' => true, 'type' => 'string', 'pattern' => '^\\d{4}-\\d{2}-\\d{2}$' ) ),
				'callback'            => function ( WP_REST_Request $r ) {
					return ipob_mail_alert_log( $r['date'] );
				},
			),
			array(
				'methods'             => 'POST',
				'permission_callback' => function () {
					return current_user_can( 'edit_posts' );
				},
				'callback'            => function ( WP_REST_Request $r ) {
					$date = (string) $r['date'];
					if ( ! preg_match( '/^\d{4}-\d{2}-\d{2}$/', $date ) ) {
						return new WP_Error( 'ipob_bad_date', 'date must be YYYY-MM-DD', array( 'status' => 400 ) );
					}
					$log = ipob_mail_alert_log( $date );
					foreach ( (array) $r['events'] as $key ) {
						$key = substr( sanitize_text_field( (string) $key ), 0, 120 );
						if ( '' !== $key && ! in_array( $key, $log['events'], true ) ) {
							$log['events'][] = $key;
						}
					}
					foreach ( (array) $r['hashes'] as $hash ) {
						if ( is_string( $hash ) && preg_match( '/^[0-9a-f]{64}$/', $hash ) ) {
							$log['counts'][ $hash ] = ( $log['counts'][ $hash ] ?? 0 ) + 1;
						}
					}
					update_option( IPOB_MAIL_OPT_ALERT_LOG, $log, false );
					return $log;
				},
			),
		)
	);
	register_rest_route(
		'ipob/v1',
		'/mail-bounces',
		array(
			array(
				'methods'             => 'GET',
				'permission_callback' => function () {
					return current_user_can( 'edit_posts' );
				},
				'callback'            => function () {
					$b = ipob_mail_bounces();
					return array( 'tracked' => count( $b['list'] ), 'inactive' => count( ipob_mail_bounced_hashes( $b ) ), 'processed' => count( $b['seen'] ) );
				},
			),
			array(
				'methods'             => 'POST',
				'permission_callback' => 'ipob_mail_can_write_bounces',
				'callback'            => function ( WP_REST_Request $r ) {
					$reports = $r['bounces'];
					if ( ! is_array( $reports ) || count( $reports ) > 2000 ) {
						return new WP_Error( 'ipob_bad_bounces', 'bounces must be a list of at most 2000 reports', array( 'status' => 400 ) );
					}
					return ipob_mail_apply_bounces( $reports, rest_sanitize_boolean( $r['dry_run'] ?? false ) );
				},
			),
		)
	);
	register_rest_route(
		'ipob/v1',
		'/mail-secret',
		array(
			'methods'             => 'GET',
			'permission_callback' => 'ipob_mail_can_read_secret',
			'callback'            => function () {
				$resp = new WP_REST_Response( array( 'secret' => ipob_mail_secret(), 'source' => ipob_mail_secret_source() ), 200 );
				$resp->header( 'Cache-Control', 'no-store, private' );
				return $resp;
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
					'secret_source'        => ipob_mail_secret_source(),
					'secret_autoloaded'    => ipob_mail_secret_autoloaded(),
					'theme_alerts_allowed' => ipob_mail_theme_alerts_allowed(),
					'blocked_alerts'       => (int) get_option( IPOB_MAIL_OPT_BLOCKED, 0 ),
					'unsubscribed'         => count( ipob_mail_suppressed() ),
					'bounced'              => count( ipob_mail_bounced_hashes() ),
					'paused'               => count( ipob_mail_paused_hashes() ),
					'tracking'             => true,
					'live'                 => ipob_mail_live(),
					'instant_welcome'      => true,
					'reactivate_on_signup' => true,
					'saved_preferences'    => count( ipob_mail_all_prefs() ),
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
