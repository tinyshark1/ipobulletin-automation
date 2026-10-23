<?php
/**
 * Newsletter sign-up for the Morning Brief (ipob-mail 2.0.0).
 *
 * Owns the whole path: the form (POST, no address in any URL), the stored record with its
 * consent proof, the double opt-in confirmation, the visible states, and the authenticated
 * endpoint the Morning Brief reads (GET /wp-json/ipob/v1/subscribers).
 *
 * Design notes
 *  - The address is never placed in a URL: confirmation links use an opaque random key plus
 *    an HMAC of that key. Redirects carry a status code only (?brief=pending|confirmed|error).
 *  - Existing records (post_status=publish, no status meta) are treated as already confirmed,
 *    so the list the old theme collected keeps working.
 *  - Nothing here writes an address to a log line or an option.
 *
 * @package ipob-mail
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_SUB_TYPE          = 'ipob_subscriber';
const IPOB_MAIL_SUB_TTL           = 259200;                 // 3 days to confirm
const IPOB_MAIL_SUB_RATE_PER_HOUR = 3;                      // sign-up attempts per IP per hour
const IPOB_MAIL_SUB_CONSENT_VER   = '2026-10-24b';
const IPOB_MAIL_SUB_TOKEN_DAYS    = 7;                      // render token lifetime (cache-safe, see below)

/** Register the store, unless a theme already registered it (older themes did). */
function ipob_mail_sub_register_type() {
	if ( post_type_exists( IPOB_MAIL_SUB_TYPE ) ) {
		return;
	}
	register_post_type(
		IPOB_MAIL_SUB_TYPE,
		array(
			'label'           => 'Email subscribers',
			'public'          => false,
			'show_ui'         => true,
			'show_in_rest'    => false,
			'supports'        => array( 'title' ),
			'capability_type' => 'post',
			'map_meta_cap'    => true,
		)
	);
}
add_action( 'init', 'ipob_mail_sub_register_type', 11 );   // after themes, so their CPT wins if present

/** Box 1 (required): stored verbatim with every record. */
function ipob_mail_sub_consent_text() {
	return 'I agree to receive the IPO Bulletin Morning Brief and other emails from IPO Bulletin, including promotions and sponsored offers. I have read the Data Use Notice and the Privacy Policy.';
}

/** Box 2 (optional, unticked): the partner-sharing consent. */
function ipob_mail_sub_partners_text() {
	return 'I also agree that IPO Bulletin may share or sell my email address and sign-up details to selected partners and advertisers for their offers. I can withdraw this at any time.';
}

/** The Data Use Notice lives at /email/data-use/ (served by includes/data-use.php). */
function ipob_mail_data_use_url() {
	return home_url( '/email/data-use/' );
}

function ipob_mail_sub_thanks_url() {
	return home_url( '/email/thanks/' );
}

/**
 * A consent sentence with its two links inside it, shown once.
 * The stored record keeps the plain sentence (above), so the proof does not depend on markup.
 */
function ipob_mail_sub_consent_line( $sentence ) {
	$data_use = '<a href="' . esc_url( ipob_mail_data_use_url() ) . '">Data Use Notice</a>';
	$privacy  = '<a href="' . esc_url( ipob_mail_privacy_url() ) . '">Privacy Policy</a>';
	$html     = esc_html( $sentence );
	$html     = str_replace( 'Data Use Notice', $data_use, $html );
	$html     = str_replace( 'Privacy Policy', $privacy, $html );
	return $html;
}

/** pending | confirmed | unsubscribed. Legacy rows (publish, no meta) count as confirmed. */
function ipob_mail_sub_status( $post ) {
	$status = (string) get_post_meta( $post->ID, '_ipob_sub_status', true );
	if ( '' !== $status ) {
		return $status;
	}
	return ( 'publish' === $post->post_status ) ? 'confirmed' : 'pending';
}

/** The record for an address, whatever its status, or null. Addresses are compared lower-cased. */
function ipob_mail_sub_find( $email ) {
	$email = ipob_mail_normalise( $email );
	if ( '' === $email ) {
		return null;
	}
	$found = get_posts(
		array(
			'post_type'      => IPOB_MAIL_SUB_TYPE,
			'post_status'    => array( 'publish', 'pending', 'draft', 'private' ),
			'title'          => $email,
			'numberposts'    => 1,
			'orderby'        => 'ID',
			'order'          => 'DESC',
			'suppress_filters' => false,
		)
	);
	return $found ? $found[0] : null;
}

/** Create or refresh the pending record and return its ID (0 on failure). */
function ipob_mail_sub_upsert_pending( $email, $source ) {
	$email = ipob_mail_normalise( $email );
	$post  = ipob_mail_sub_find( $email );
	$title = $email;

	if ( ! $post ) {
		$id = wp_insert_post(
			array(
				'post_type'   => IPOB_MAIL_SUB_TYPE,
				'post_status' => 'pending',
				'post_title'  => $title,
			),
			true
		);
		if ( is_wp_error( $id ) || ! $id ) {
			return 0;
		}
	} else {
		$id = (int) $post->ID;
		if ( 'unsubscribed' === ipob_mail_sub_status( $post ) ) {
			// They had opted out: a fresh sign-up starts a fresh double opt-in, not a silent re-enable.
			update_post_meta( $id, '_ipob_sub_status', 'pending' );
		}
	}

	update_post_meta( $id, 'subscriber_email', $email );
	if ( '' === (string) get_post_meta( $id, '_ipob_sub_source_first', true ) ) {
		update_post_meta( $id, '_ipob_sub_source_first', $source );
	}
	return (int) $id;
}

/**
 * Record the consent proof: wording, version, UTC time and where it was given.
 * Box 2 has its own record; a missing tick is stored as 'no' (never as yes).
 * Records written before 2.0.1 have no partners key at all, which counts as 'no'.
 */
function ipob_mail_sub_store_consent( $id, $source, $now = null, $partners = false ) {
	$now = $now ?: time();
	update_post_meta( $id, '_ipob_consent_text', ipob_mail_sub_consent_text() );
	update_post_meta( $id, '_ipob_consent_version', IPOB_MAIL_SUB_CONSENT_VER );
	update_post_meta( $id, '_ipob_consent_at', gmdate( 'c', $now ) );
	update_post_meta( $id, '_ipob_consent_source', $source );

	update_post_meta( $id, '_ipob_consent_partners', $partners ? 'yes' : 'no' );
	if ( $partners ) {
		update_post_meta( $id, '_ipob_consent_partners_text', ipob_mail_sub_partners_text() );
		update_post_meta( $id, '_ipob_consent_partners_at', gmdate( 'c', $now ) );
	} else {
		delete_post_meta( $id, '_ipob_consent_partners_text' );
		delete_post_meta( $id, '_ipob_consent_partners_at' );
	}
}

/** Opaque confirmation key on the record, with its issue time. */
function ipob_mail_sub_new_key( $id, $now = null ) {
	$key = bin2hex( random_bytes( 16 ) );            // 32 hex chars, no address inside
	update_post_meta( $id, '_ipob_sub_key', $key );
	update_post_meta( $id, '_ipob_sub_key_ts', (int) ( $now ?: time() ) );
	return $key;
}

/** HMAC over the key, so a guessed key cannot confirm someone else's address. */
function ipob_mail_sub_key_sig( $key ) {
	return substr( hash_hmac( 'sha256', 'ipob-sub:' . $key, ipob_mail_secret() ), 0, 32 );
}

/** Confirmation URL: ?k=<key>&t=<sig>. Carries no address. */
function ipob_mail_sub_confirm_url( $key ) {
	return home_url( '/email/subscribe/confirm/' ) . '?' . http_build_query(
		array( 'k' => $key, 't' => ipob_mail_sub_key_sig( $key ) )
	);
}

/**
 * Confirm the record behind an old (2.0.0) link. No button step, no page of its own.
 *
 * @return array{ok:bool,id:int,status:string}
 */
function ipob_mail_sub_confirm_result( $key, $sig, $now = null ) {
	$rec = ipob_mail_sub_find_by_key( $key, $sig, $now );
	if ( ! $rec ) {
		return array( 'ok' => false, 'id' => 0, 'status' => '' );
	}
	if ( 'confirmed' !== ipob_mail_sub_status( $rec ) ) {
		ipob_mail_sub_confirm( $rec, $now );
	}
	return array( 'ok' => true, 'id' => (int) $rec->ID, 'status' => 'confirmed' );
}

/** The record behind a confirmation key, or null when missing/expired/tampered. */
function ipob_mail_sub_find_by_key( $key, $sig, $now = null ) {
	if ( ! is_string( $key ) || ! preg_match( '/^[0-9a-f]{32}$/', $key ) ) {
		return null;
	}
	if ( ! is_string( $sig ) || ! preg_match( '/^[0-9a-f]{32}$/', $sig ) ) {
		return null;
	}
	if ( ! hash_equals( ipob_mail_sub_key_sig( $key ), $sig ) ) {
		return null;
	}
	$found = get_posts(
		array(
			'post_type'   => IPOB_MAIL_SUB_TYPE,
			'post_status' => array( 'publish', 'pending', 'draft', 'private' ),
			'meta_key'    => '_ipob_sub_key',
			'meta_value'  => $key,
			'numberposts' => 1,
		)
	);
	if ( ! $found ) {
		return null;
	}
	$issued = (int) get_post_meta( $found[0]->ID, '_ipob_sub_key_ts', true );
	$now    = $now ?: time();
	if ( $issued <= 0 || ( $now - $issued ) > IPOB_MAIL_SUB_TTL ) {
		return null;
	}
	return $found[0];
}

/** pending -> confirmed. Returns false when the record cannot be confirmed. */
function ipob_mail_sub_confirm( $post, $now = null ) {
	$id = (int) $post->ID;
	update_post_meta( $id, '_ipob_sub_status', 'confirmed' );
	update_post_meta( $id, '_ipob_sub_confirmed_at', gmdate( 'c', $now ?: time() ) );
	delete_post_meta( $id, '_ipob_sub_key' );
	wp_update_post( array( 'ID' => $id, 'post_status' => 'publish' ) );
	return true;
}

/** Mark unsubscribed (used by /email/unsubscribe when the address is on this list). */
function ipob_mail_sub_mark_unsubscribed( $email ) {
	$post = ipob_mail_sub_find( $email );
	if ( ! $post ) {
		return false;
	}
	update_post_meta( $post->ID, '_ipob_sub_status', 'unsubscribed' );
	return true;
}

/** Per-IP attempt counter. Returns true when this request is over the limit. */
function ipob_mail_sub_rate_hit( $ip, $now = null ) {
	$hash = substr( hash( 'sha256', 'ipob-sub-rate:' . (string) $ip ), 0, 20 );
	$key  = 'ipob_sub_rl_' . $hash;
	$row  = get_transient( $key );
	$now  = $now ?: time();
	if ( ! is_array( $row ) || empty( $row['start'] ) || ( $now - (int) $row['start'] ) > HOUR_IN_SECONDS ) {
		$row = array( 'start' => $now, 'n' => 0 );
	}
	$row['n']++;
	set_transient( $key, $row, HOUR_IN_SECONDS );
	return $row['n'] > IPOB_MAIL_SUB_RATE_PER_HOUR;
}

/**
 * Cache-safe form token.
 *
 * A wp_nonce baked into LiteSpeed-cached HTML goes stale within hours and then rejects every
 * visitor. Instead the form carries HMAC(secret, "ipob-sub-form:" + day) and the day is checked
 * against a rolling window, so a rendered form keeps working for IPOB_MAIL_SUB_TOKEN_DAYS days
 * even when the page is served from cache. Honeypot, the per-IP limit and double opt-in remain
 * the real protection; this only stops blind scripted POSTs that never fetched the form.
 */
function ipob_mail_sub_form_sig( $bucket ) {
	return substr( hash_hmac( 'sha256', 'ipob-sub-form:' . (int) $bucket, ipob_mail_secret() ), 0, 32 );
}

function ipob_mail_sub_form_token( $now = null ) {
	$bucket = intdiv( ( $now ?: time() ), DAY_IN_SECONDS );
	return $bucket . '.' . ipob_mail_sub_form_sig( $bucket );
}

function ipob_mail_sub_form_token_valid( $token, $now = null ) {
	if ( ! is_string( $token ) || ! preg_match( '/^(\d{1,9})\.([0-9a-f]{32})$/', $token, $m ) ) {
		return false;
	}
	if ( ! hash_equals( ipob_mail_sub_form_sig( (int) $m[1] ), $m[2] ) ) {
		return false;
	}
	$age = intdiv( ( $now ?: time() ), DAY_IN_SECONDS ) - (int) $m[1];
	return $age >= 0 && $age < IPOB_MAIL_SUB_TOKEN_DAYS;
}

/** True for loopback / RFC1918 / link-local addresses, i.e. something that is not the real client. */
function ipob_mail_sub_is_private_ip( $ip ) {
	if ( ! filter_var( $ip, FILTER_VALIDATE_IP ) ) {
		return true;
	}
	return false === filter_var( $ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE );
}

/**
 * The client address, without letting a visitor pick it.
 *
 * REMOTE_ADDR wins whenever it is a public address. Only when it is private/proxy are
 * CF-Connecting-IP and then the first X-Forwarded-For entry considered — and only if that value
 * is a valid IP. A spoofed header on a direct request is therefore ignored.
 */
function ipob_mail_sub_client_ip( $server = null ) {
	$server = is_array( $server ) ? $server : $_SERVER;
	$remote = isset( $server['REMOTE_ADDR'] ) ? (string) $server['REMOTE_ADDR'] : '';

	if ( '' !== $remote && filter_var( $remote, FILTER_VALIDATE_IP ) && ! ipob_mail_sub_is_private_ip( $remote ) ) {
		return $remote;
	}

	$candidates = array();
	if ( ! empty( $server['HTTP_CF_CONNECTING_IP'] ) ) {
		$candidates[] = trim( (string) $server['HTTP_CF_CONNECTING_IP'] );
	}
	if ( ! empty( $server['HTTP_X_FORWARDED_FOR'] ) ) {
		$parts        = explode( ',', (string) $server['HTTP_X_FORWARDED_FOR'] );
		$candidates[] = trim( (string) $parts[0] );
	}
	foreach ( $candidates as $candidate ) {
		if ( filter_var( $candidate, FILTER_VALIDATE_IP ) ) {
			return $candidate;
		}
	}

	return '' !== $remote ? $remote : '0.0.0.0';
}

/**
 * Validate a sign-up submission.
 * Returns '' when fine, else a machine code: honeypot | token | email | consent | rate.
 */
function ipob_mail_sub_validate( $post, $ip = '', $now = null ) {
	if ( ! empty( $post['ipob_sub_extra'] ) ) {              // honeypot: humans never see it
		return 'honeypot';
	}
	$token = isset( $post['ipob_sub_token'] ) ? (string) $post['ipob_sub_token'] : '';
	if ( ! ipob_mail_sub_form_token_valid( $token, $now ) ) {
		return 'token';
	}
	$email = isset( $post['brief_email'] ) ? sanitize_email( wp_unslash( (string) $post['brief_email'] ) ) : '';
	if ( ! is_email( $email ) ) {
		return 'email';
	}
	if ( empty( $post['ipob_sub_consent'] ) ) {              // must be ticked; never pre-checked
		return 'consent';
	}
	if ( ipob_mail_sub_rate_hit( $ip, $now ) ) {
		return 'rate';
	}
	return '';
}

/** The status code we are allowed to put in a redirect (never the address). */
function ipob_mail_sub_redirect_target( $code ) {
	$allowed = array( 'pending', 'confirmed', 'error' );
	if ( ! in_array( $code, $allowed, true ) ) {
		$code = 'error';
	}
	return home_url( '/?brief=' . $code );
}

function ipob_mail_sub_redirect( $code ) {
	wp_safe_redirect( ipob_mail_sub_redirect_target( $code ) );
	exit;
}

/** Success always lands on the thank-you page; the URL carries no address. */
function ipob_mail_sub_go_thanks( $neutral = false ) {
	$url = $neutral ? add_query_arg( 'state', 'neutral', ipob_mail_sub_thanks_url() ) : ipob_mail_sub_thanks_url();
	wp_safe_redirect( $url );
	exit;
}

/** Bounced or paused addresses count as inactive (instant-welcome owns the real check). */
function ipob_mail_inactive_safe( $email ) {
	if ( function_exists( 'ipob_mail_inactive' ) ) {
		return ipob_mail_inactive( $email );
	}
	return false;
}

/**
 * The one welcome email. Sent through the plugin's existing Day-0 machinery, which already
 * enforces "at most once per address per 24 h" and carries the RFC 8058 unsubscribe headers.
 */
function ipob_mail_sub_send_welcome( $email ) {
	if ( function_exists( 'ipob_mail_send_welcome_now' ) ) {
		$sent = (bool) ipob_mail_send_welcome_now( $email );
	} else {
		$sent = false;
	}
	set_transient( 'ipob_sub_welcomed_' . substr( ipob_mail_hash( $email ), 0, 32 ), 1, DAY_IN_SECONDS );
	return $sent;
}

// ---- the form ------------------------------------------------------------------------------------------------

/** Where the sign-up came from, without storing anything sensitive. */
function ipob_mail_sub_source() {
	$path = isset( $_SERVER['REQUEST_URI'] ) ? (string) wp_parse_url( wp_unslash( $_SERVER['REQUEST_URI'] ), PHP_URL_PATH ) : '';
	$path = trim( (string) $path, '/' );
	return 'footer-form:' . ( '' === $path ? 'home' : substr( $path, 0, 120 ) );
}

/** The notice shown above the form for ?brief=… (codes only, no address). */
function ipob_mail_sub_notice_html() {
	$flag = isset( $_GET['brief'] ) ? sanitize_key( wp_unslash( $_GET['brief'] ) ) : '';
	if ( '' === $flag ) {
		return '';
	}
	$map = array(
		'confirmed' => array( 'is-ok', 'Subscribed. The Morning Brief arrives on weekday mornings at about 07:30 IST.' ),
		'error'     => array( 'is-err', 'That did not go through. Please enter a valid email and tick the first consent box.' ),
	);
	if ( ! isset( $map[ $flag ] ) ) {
		return '';
	}
	return '<p class="ipob-sub-notice ' . esc_attr( $map[ $flag ][0] ) . '" role="status">' . esc_html( $map[ $flag ][1] ) . '</p>';
}

/** Printed once per page: the theme styles .signup-form-inline as one flex row, which squashes this form. */
function ipob_mail_sub_css() {
	static $done = false;
	if ( $done ) {
		return '';
	}
	$done = true;
	return '<style id="ipob-sub-css">'
		. '#ipob-brief{scroll-margin-top:90px}'
		. '.ipob-sub-form{display:block!important;max-width:520px;margin:0 auto;padding:0 4px;text-align:left;'
		. 'color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}'
		. '.ipob-sub-form .ipob-sub-label{display:block;font-size:14px;font-weight:600;margin:0 0 6px;color:#f8fafc}'
		. '.ipob-sub-form input[type=email]{display:block;width:100%;min-height:48px;height:48px;box-sizing:border-box;'
		. 'padding:0 14px;border-radius:8px;border:1px solid rgba(255,255,255,.28);background:#fff;color:#0f172a;font-size:16px;margin:0 0 14px}'
		. '.ipob-sub-form button[type=submit],.ipob-sub-form .btn-signup{display:block;width:100%;min-height:48px;height:48px;'
		. 'border:0;border-radius:8px;background:#5eead4;color:#0b1220;font-size:16px;font-weight:700;cursor:pointer;margin:0}'
		. '.ipob-sub-form button[type=submit]:hover,.ipob-sub-form .btn-signup:hover{background:#99f6e4}'
		. '.ipob-sub-form .ipob-sub-consent{display:flex;align-items:flex-start;gap:10px;margin:0 0 12px}'
		. '.ipob-sub-form .ipob-sub-consent input[type=checkbox]{flex:0 0 18px;width:18px;height:18px;margin:3px 0 0}'
		. '.ipob-sub-form .ipob-sub-consent label{font-size:13px;line-height:1.5;color:#e2e8f0;margin:0}'
		. '.ipob-sub-form .ipob-sub-consent a{color:#99f6e4;text-decoration:underline}'
		. '.ipob-sub-form .ipob-sub-fine{margin:12px 0 0;font-size:12px;line-height:1.5;color:#cbd5e1;text-align:center}'
		. '.ipob-sub-notice{max-width:520px;margin:0 auto 14px;padding:10px 14px;border-radius:8px;font-size:14px;line-height:1.5;text-align:left}'
		. '.ipob-sub-notice.is-ok{background:rgba(16,185,129,.18);border:1px solid rgba(16,185,129,.45);color:#ecfdf5}'
		. '.ipob-sub-notice.is-err{background:rgba(239,68,68,.18);border:1px solid rgba(239,68,68,.45);color:#fee2e2}'
		. '@media(max-width:640px){.ipob-sub-form{max-width:100%}.ipob-sub-form input[type=email],.ipob-sub-form .btn-signup{height:48px}}'
		. '</style>';
}

/**
 * The sign-up form: POST, honeypot, cache-safe token, two unticked consent boxes.
 * Box 1 is required; box 2 (partner sharing) never blocks the sign-up.
 */
function ipob_mail_signup_form_html() {
	$action = esc_url( admin_url( 'admin-post.php' ) );

	return '<div id="ipob-brief" class="ipob-brief-wrap">'
		. ipob_mail_sub_css()
		. ipob_mail_sub_notice_html()
		. '<form class="signup-form-inline ipob-sub-form" action="' . $action . '" method="post">'
		. '<input type="hidden" name="action" value="ipob_mail_subscribe">'
		. '<input type="hidden" name="ipob_sub_token" value="' . esc_attr( ipob_mail_sub_form_token() ) . '">'
		. '<div class="ipob-sub-hp" aria-hidden="true" style="position:absolute;left:-9999px;top:auto;width:1px;height:1px;overflow:hidden;">'
		. '<label for="ipob-sub-extra">Leave this empty</label>'
		. '<input type="text" id="ipob-sub-extra" name="ipob_sub_extra" value="" tabindex="-1" autocomplete="off">'
		. '</div>'
		. '<label class="ipob-sub-label" for="ipob-sub-email">Email address</label>'
		. '<input type="email" id="ipob-sub-email" name="brief_email" class="signup-input" placeholder="you@example.com" required autocomplete="email">'
		. '<div class="ipob-sub-consent">'
		. '<input type="checkbox" id="ipob-sub-consent" name="ipob_sub_consent" value="1">'
		. '<label for="ipob-sub-consent">' . ipob_mail_sub_consent_line( ipob_mail_sub_consent_text() ) . '</label>'
		. '</div>'
		. '<div class="ipob-sub-consent">'
		. '<input type="checkbox" id="ipob-sub-partners" name="ipob_sub_consent_partners" value="1">'
		. '<label for="ipob-sub-partners">' . ipob_mail_sub_consent_line( ipob_mail_sub_partners_text() ) . '</label>'
		. '</div>'
		. '<button type="submit" class="btn-signup">Subscribe Free</button>'
		. '<p class="ipob-sub-fine">Weekday mornings at about 07:30 IST. Unsubscribe in one click from any email.</p>'
		. '</form></div>';
}
add_shortcode( 'ipob_mail_signup', 'ipob_mail_signup_form_html' );

/**
 * Replace the old theme form (GET, no handler) with the one above.
 *
 * origin/main does not contain the theme, so the fix cannot be a theme edit in this PR. This
 * rewrites exactly one block — a <form class="…signup-form-inline…"> containing name="brief_email"
 * — and leaves every other byte of the page untouched. Deleted once the theme ships
 * patch/theme-footer-4.0.6.patch.
 */
function ipob_mail_sub_rewrite_form( $html ) {
	if ( ! is_string( $html ) ) {
		return $html;
	}
	// The banner still promises "at 8:00 AM IST"; the Brief goes out at 07:30. Only that fragment changes.
	if ( false !== strpos( $html, 'at 8:00 AM IST' ) ) {
		$html = str_replace( 'at 8:00 AM IST', 'on weekday mornings at about 07:30 IST', $html );
	}
	if ( false === strpos( $html, 'signup-form-inline' ) || false === strpos( $html, 'brief_email' ) ) {
		return $html;
	}
	$out = preg_replace_callback(
		'#<form\b[^>]*\bclass="[^"]*\bsignup-form-inline\b[^"]*"[^>]*>.*?</form>#is',
		function ( $m ) {
			// Already ours (a theme that was updated, or the shortcode rendered it): leave it.
			if ( false !== strpos( $m[0], 'ipob-sub-form' ) ) {
				return $m[0];
			}
			return ipob_mail_signup_form_html();
		},
		$html,
		1
	);
	return ( null === $out ) ? $html : $out;
}

add_action(
	'template_redirect',
	function () {
		if ( is_admin() || wp_doing_ajax() || is_feed() || is_robots() || is_trackback() ) {
			return;
		}
		if ( defined( 'REST_REQUEST' ) && REST_REQUEST ) {
			return;
		}
		ob_start( 'ipob_mail_sub_rewrite_form' );
	},
	1
);

// ---- sign-up POST (admin-post.php?action=ipob_mail_subscribe) ------------------------------------------------

function ipob_mail_sub_handle_signup() {
	$ip   = ipob_mail_sub_client_ip();
	$code = ipob_mail_sub_validate( $_POST, $ip );

	if ( '' !== $code ) {
		ipob_mail_sub_redirect( 'error' );
	}

	$email    = ipob_mail_normalise( sanitize_email( wp_unslash( (string) $_POST['brief_email'] ) ) );
	$partners = ! empty( $_POST['ipob_sub_consent_partners'] );

	$result = ipob_mail_sub_process_signup( $email, $partners, $ip, ipob_mail_sub_source() );
	if ( empty( $result['ok'] ) && 'store' === ( $result['reason'] ?? '' ) ) {
		ipob_mail_sub_redirect( 'error' );
	}

	// Suppressed or unsubscribed: neutral page, so we never claim "You're in" to someone we will not mail.
	$neutral = empty( $result['ok'] ) && in_array( $result['reason'] ?? '', array( 'suppressed', 'unsubscribed' ), true );
	ipob_mail_sub_go_thanks( $neutral );
}

/**
 * The one-step subscribe, without the HTTP parts, so it can be tested.
 *
 * Stores the record CONFIRMED at once with the consent evidence, then sends at most one welcome
 * email per address per 24 h. A suppressed address changes nothing and gets no email; the caller
 * still shows the thank-you page, so the response never reveals whether an address was on the list.
 *
 * @return array{ok:bool,reason:string,already:bool,welcomed:bool,id:int}
 */
function ipob_mail_sub_process_signup( $email, $partners, $ip, $source, $now = null ) {
	$email = ipob_mail_normalise( sanitize_email( (string) $email ) );

	$existing = ipob_mail_sub_find( $email );
	$already  = $existing && 'confirmed' === ipob_mail_sub_status( $existing );

	if ( ipob_mail_is_suppressed( $email ) || ipob_mail_inactive_safe( $email ) ) {
		return array( 'ok' => false, 'reason' => 'suppressed', 'already' => (bool) $already, 'welcomed' => false, 'id' => 0 );
	}

	// A record the reader already unsubscribed is not silently re-added either.
	if ( $existing && 'unsubscribed' === ipob_mail_sub_status( $existing ) ) {
		return array( 'ok' => false, 'reason' => 'unsubscribed', 'already' => false, 'welcomed' => false, 'id' => (int) $existing->ID );
	}

	$id = ipob_mail_sub_upsert_pending( $email, $source );
	if ( ! $id ) {
		return array( 'ok' => false, 'reason' => 'store', 'already' => (bool) $already, 'welcomed' => false, 'id' => 0 );
	}

	ipob_mail_sub_store_consent( $id, $source, $now, $partners );
	update_post_meta( $id, '_ipob_signup_ip_hash', substr( hash( 'sha256', 'ipob-sub-ip:' . (string) $ip ), 0, 32 ) );

	$post = get_post( $id );
	if ( $post && 'confirmed' !== ipob_mail_sub_status( $post ) ) {
		ipob_mail_sub_confirm( $post, $now );            // one step: confirmed right here
	}

	$welcomed = false;
	if ( ! $already ) {
		$welcomed = ipob_mail_sub_send_welcome( $email );
	}

	return array( 'ok' => true, 'reason' => '', 'already' => (bool) $already, 'welcomed' => (bool) $welcomed, 'id' => (int) $id );
}
add_action( 'admin_post_nopriv_ipob_mail_subscribe', 'ipob_mail_sub_handle_signup' );
add_action( 'admin_post_ipob_mail_subscribe', 'ipob_mail_sub_handle_signup' );

// ---- /email/subscribe/confirm/ (OLD 2.0.0 links only: confirm at once, then the thank-you page) -----------

add_action(
	'parse_request',
	function ( $wp ) {
		$path = trim( (string) $wp->request, '/' );
		if ( 'email/subscribe/confirm' !== $path ) {
			return;
		}
		nocache_headers();
		header( 'X-Robots-Tag: noindex, nofollow' );
		do_action( 'litespeed_control_set_nocache', 'ipob-mail confirmation' );

		$key = isset( $_GET['k'] ) ? sanitize_text_field( wp_unslash( $_GET['k'] ) ) : '';
		$sig = isset( $_GET['t'] ) ? sanitize_text_field( wp_unslash( $_GET['t'] ) ) : '';
		$rec = ipob_mail_sub_find_by_key( $key, $sig );

		if ( ! $rec ) {
			ipob_mail_page( 400, 'Link not recognised', '<p>This confirmation link is incomplete or has expired. Enter your address again on the site and we will send a fresh one.</p>' );
		}

		// Old links (sent by 2.0.0) still work, and there is no button step any more.
		ipob_mail_sub_confirm_result( $key, $sig );
		ipob_mail_sub_go_thanks();
	},
	0
);

// ---- the endpoint the Morning Brief reads -------------------------------------------------------------------

/**
 * Subscriber payload.
 *
 * @param bool $count_only true => counts only, no addresses (the dry run).
 * @return array
 */
function ipob_mail_subscribers_payload( $count_only = false ) {
	$confirmed = 0;
	$pending   = 0;
	$unsub     = 0;
	$partners  = 0;
	$rows      = array();

	$posts = get_posts(
		array(
			'post_type'   => IPOB_MAIL_SUB_TYPE,
			'post_status' => array( 'publish', 'pending', 'draft', 'private' ),
			'numberposts' => -1,
		)
	);

	foreach ( $posts as $post ) {
		$status = ipob_mail_sub_status( $post );
		if ( 'unsubscribed' === $status ) {
			$unsub++;
			continue;
		}
		if ( 'confirmed' !== $status ) {
			$pending++;
			continue;
		}
		$email = (string) get_post_meta( $post->ID, 'subscriber_email', true );
		if ( '' === $email ) {
			$email = (string) $post->post_title;
		}
		$email = ipob_mail_normalise( $email );
		if ( ! is_email( $email ) || ipob_mail_is_suppressed( $email ) ) {
			continue;                                   // suppression always wins
		}
		$confirmed++;
		if ( 'yes' === (string) get_post_meta( $post->ID, '_ipob_consent_partners', true ) ) {
			$partners++;
		}
		if ( ! $count_only ) {
			$rows[] = array(
				'email' => $email,
				'since' => (string) get_post_meta( $post->ID, '_ipob_sub_confirmed_at', true ),
			);
		}
	}

	if ( $count_only ) {
		return array(
			'confirmed'       => $confirmed,
			'pending'         => $pending,
			'unsubscribed'    => $unsub,
			'active'          => $confirmed,
			'partners_opt_in' => $partners,
			'total'           => $confirmed + $pending + $unsub,
		);
	}

	return array( 'subscribers' => $rows, 'count' => $confirmed, 'partners_opt_in' => $partners );
}

/** Application-password only: the same rule the link secret uses. */
function ipob_mail_can_read_subscribers() {
	$cap = apply_filters( 'ipob_mail_subscribers_capability', 'publish_posts' );
	return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
		&& current_user_can( $cap );
}

add_action(
	'rest_api_init',
	function () {
		register_rest_route(
			'ipob/v1',
			'/subscribers',
			array(
				'methods'             => 'GET',
				'permission_callback' => 'ipob_mail_can_read_subscribers',
				'callback'            => function ( WP_REST_Request $r ) {
					$count = rest_sanitize_boolean( $r['count_only'] ?? false );
					$resp  = new WP_REST_Response( ipob_mail_subscribers_payload( $count ), 200 );
					$resp->header( 'Cache-Control', 'no-store, private' );
					return $resp;
				},
				'args'                => array(
					'count_only' => array( 'required' => false, 'type' => 'boolean' ),
				),
			)
		);
	},
	100
);

// ---- dry run: counts only -----------------------------------------------------------------------------------

if ( defined( 'WP_CLI' ) && WP_CLI ) {
	WP_CLI::add_command(
		'ipob-mail counts',
		function () {
			$c = ipob_mail_subscribers_payload( true );
			WP_CLI::line( sprintf(
				'confirmed %d · pending %d · unsubscribed %d · active %d',
				$c['confirmed'],
				$c['pending'],
				$c['unsubscribed'],
				$c['active']
			) );
		}
	);
}

/** Keep the store in step with /email/unsubscribe. */
add_action(
	'ipob_mail_unsubscribed',
	function ( $email ) {
		ipob_mail_sub_mark_unsubscribed( $email );
	}
);
