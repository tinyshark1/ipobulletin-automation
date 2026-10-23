<?php
/**
 * Link-signing secret (ipob-mail 2.0.5).
 *
 * Kept in its own file so tests can load exactly these four functions. The secret lives in the
 * non-autoloaded option ipob_mail_secret and is created once on first use; replacing the plugin
 * must never regenerate it, or every cached sign-up form and every emailed unsubscribe link breaks.
 *
 * @package ipob-mail
 */

defined( 'ABSPATH' ) || exit;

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
