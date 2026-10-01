<?php
/**
 * "Forward to a friend" referrals (ipob-mail 1.6.0). Counts only, no rewards.
 *
 * Every email carries the reader's share link https://ipobulletin.com/?ref=<code>, where code = first 12 hex chars of
 * HMAC(secret, "ipob-ref:" + address) (mailer/links.py ref_code): it can't be turned back into the address.
 *  1. A visit with a valid ?ref= stores the code in a functional cookie (ipob_ref, 30 days, nothing else).
 *  2. When a form is then submitted with an email address (the theme's subscribe box, by AJAX, REST or a normal
 *     POST), that address's hash is noted as "pending" with the code. Self-referrals are ignored.
 *  3. It is counted only when the pipeline confirms the address really appeared on the subscriber list
 *     (tools/welcome_series.py → POST /ipob/v1/mail-referrals { confirm: [hash…] }).
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_OPT_REF_PENDING = 'ipob_mail_ref_pending';
const IPOB_MAIL_OPT_REF_COUNTS  = 'ipob_mail_ref_counts';
const IPOB_MAIL_REF_COOKIE      = 'ipob_ref';
const IPOB_MAIL_REF_DAYS        = 30;

function ipob_mail_ref_code( $email ) {
	return substr( hash_hmac( 'sha256', 'ipob-ref:' . ipob_mail_normalise( $email ), ipob_mail_secret() ), 0, 12 );
}

function ipob_mail_valid_ref( $code ) {
	return is_string( $code ) && preg_match( '/^[0-9a-f]{12}$/', $code );
}

// 1. remember the code from a shared link
add_action( 'init', function () {
	$code = isset( $_GET['ref'] ) ? strtolower( sanitize_key( wp_unslash( $_GET['ref'] ) ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
	if ( ipob_mail_valid_ref( $code ) && ! headers_sent() ) {
		setcookie( IPOB_MAIL_REF_COOKIE, $code, array(
			'expires'  => time() + IPOB_MAIL_REF_DAYS * DAY_IN_SECONDS,
			'path'     => COOKIEPATH ?: '/',
			'secure'   => is_ssl(),
			'httponly' => true,
			'samesite' => 'Lax',
		) );
		$_COOKIE[ IPOB_MAIL_REF_COOKIE ] = $code;
	}
	// 2. a form submitted with an address while the cookie is set → pending referral
	$method = $_SERVER['REQUEST_METHOD'] ?? 'GET'; // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
	$cookie = isset( $_COOKIE[ IPOB_MAIL_REF_COOKIE ] ) ? sanitize_key( wp_unslash( $_COOKIE[ IPOB_MAIL_REF_COOKIE ] ) ) : '';
	if ( 'POST' !== $method || ! ipob_mail_valid_ref( $cookie ) ) {
		return;
	}
	$email = '';
	$body  = $_POST; // phpcs:ignore WordPress.Security.NonceVerification -- only read to find an address for a pending referral
	if ( ! $body ) {
		$json = json_decode( (string) file_get_contents( 'php://input' ), true );
		$body = is_array( $json ) ? $json : array();
	}
	array_walk_recursive( $body, function ( $v ) use ( &$email ) {
		if ( ! $email && is_string( $v ) && strlen( $v ) <= 254 && is_email( trim( wp_unslash( $v ) ) ) ) {
			$email = ipob_mail_normalise( wp_unslash( $v ) );
		}
	} );
	if ( $email ) {
		ipob_mail_note_referral( $email, $cookie );
	}
}, 1 );

function ipob_mail_note_referral( $email, $code, $now = null ) {
	if ( ! ipob_mail_valid_ref( $code ) || ipob_mail_ref_code( $email ) === $code ) {
		return false;                                         // invalid or self-referral
	}
	$now     = $now ?? time();
	$pending = get_option( IPOB_MAIL_OPT_REF_PENDING, array() );
	$pending = is_array( $pending ) ? $pending : array();
	$hash    = ipob_mail_hash( $email );
	if ( isset( $pending[ $hash ] ) ) {
		return false;                                         // first referrer wins
	}
	$pending[ $hash ] = array( $code, $now );
	foreach ( $pending as $h => $row ) {                      // drop stale entries
		if ( ( $row[1] ?? 0 ) < $now - IPOB_MAIL_REF_DAYS * DAY_IN_SECONDS ) {
			unset( $pending[ $h ] );
		}
	}
	update_option( IPOB_MAIL_OPT_REF_PENDING, $pending, false );
	return true;
}

/** 3. the pipeline confirms which hashes are new subscribers; their pending referral is counted once. */
function ipob_mail_confirm_referrals( $hashes ) {
	$pending = get_option( IPOB_MAIL_OPT_REF_PENDING, array() );
	$pending = is_array( $pending ) ? $pending : array();
	$counts  = get_option( IPOB_MAIL_OPT_REF_COUNTS, array() );
	$counts  = is_array( $counts ) ? $counts : array();
	$done    = 0;
	foreach ( (array) $hashes as $h ) {
		if ( is_string( $h ) && isset( $pending[ $h ] ) ) {
			$code            = $pending[ $h ][0];
			$counts[ $code ] = ( $counts[ $code ] ?? 0 ) + 1;
			unset( $pending[ $h ] );
			$done++;
		}
	}
	update_option( IPOB_MAIL_OPT_REF_PENDING, $pending, false );
	update_option( IPOB_MAIL_OPT_REF_COUNTS, $counts, false );
	return array( 'confirmed' => $done, 'pending' => count( $pending ), 'total' => array_sum( $counts ) );
}

add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/mail-referrals', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
			'callback'            => function () {
				$counts  = get_option( IPOB_MAIL_OPT_REF_COUNTS, array() );
				$pending = get_option( IPOB_MAIL_OPT_REF_PENDING, array() );
				return array( 'counts' => (object) ( is_array( $counts ) ? $counts : array() ), 'pending' => is_array( $pending ) ? count( $pending ) : 0 );
			},
		),
		array(
			'methods'             => 'POST',
			'permission_callback' => function () {
				return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
					&& current_user_can( 'edit_posts' );
			},
			'callback'            => function ( WP_REST_Request $r ) {
				$body = $r->get_json_params();
				return ipob_mail_confirm_referrals( is_array( $body ) ? ( $body['confirm'] ?? array() ) : array() );
			},
		),
	) );
}, 100 );
