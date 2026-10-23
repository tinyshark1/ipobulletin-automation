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
const IPOB_MAIL_SUB_CONSENT_VER   = '2026-10-24';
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

/** The exact consent wording shown next to the unticked box; stored verbatim with every record. */
function ipob_mail_sub_consent_text() {
	return 'I agree to receive the IPO Bulletin Morning Brief and other IPO emails, and I have read the Privacy Policy.';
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

/** Record the consent proof: wording, version, UTC time and where it was given. */
function ipob_mail_sub_store_consent( $id, $source, $now = null ) {
	$now = $now ?: time();
	update_post_meta( $id, '_ipob_consent_text', ipob_mail_sub_consent_text() );
	update_post_meta( $id, '_ipob_consent_version', IPOB_MAIL_SUB_CONSENT_VER );
	update_post_meta( $id, '_ipob_consent_at', gmdate( 'c', $now ) );
	update_post_meta( $id, '_ipob_consent_source', $source );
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

/** Confirmation email. One mail, one link, no address in the body's URL. */
function ipob_mail_sub_send_confirmation( $email, $key ) {
	$url     = ipob_mail_sub_confirm_url( $key );
	$privacy = ipob_mail_privacy_url();
	$subject = 'Confirm your IPO Bulletin Morning Brief subscription';
	$html    = '<p>One click and you are in: <a href="' . esc_url( $url ) . '">confirm the Morning Brief</a>.</p>'
		. '<p>The link works for 3 days. If you did not ask for this, ignore this email — nothing happens and your address is not added.</p>'
		. '<p>Weekday mornings at about 07:30 IST. See our <a href="' . esc_url( $privacy ) . '">Privacy Policy</a>.</p>';
	$headers = array( 'Content-Type: text/html; charset=UTF-8' );
	return wp_mail( $email, $subject, $html, $headers );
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
		'pending'   => array( 'is-ok', 'Almost there — check your inbox and click the confirmation link.' ),
		'confirmed' => array( 'is-ok', 'Subscribed. The Morning Brief arrives on weekday mornings at about 07:30 IST.' ),
		'error'     => array( 'is-err', 'That did not go through. Please enter a valid email and tick the consent box.' ),
	);
	if ( ! isset( $map[ $flag ] ) ) {
		return '';
	}
	return '<p class="ipob-sub-notice ' . esc_attr( $map[ $flag ][0] ) . '" role="status">' . esc_html( $map[ $flag ][1] ) . '</p>';
}

/** The sign-up form itself: POST, nonce, honeypot, unticked consent with the privacy link. */
function ipob_mail_signup_form_html() {
	$action  = esc_url( admin_url( 'admin-post.php' ) );
	$privacy = esc_url( ipob_mail_privacy_url() );
	$notice  = ipob_mail_sub_notice_html();

	return $notice
		. '<form class="signup-form-inline ipob-sub-form" action="' . $action . '" method="post">'
		. '<input type="hidden" name="action" value="ipob_mail_subscribe">'
		. '<input type="hidden" name="ipob_sub_token" value="' . esc_attr( ipob_mail_sub_form_token() ) . '">'
		. '<div class="ipob-sub-hp" aria-hidden="true" style="position:absolute;left:-9999px;top:auto;width:1px;height:1px;overflow:hidden;">'
		. '<label for="ipob-sub-extra">Leave this empty</label>'
		. '<input type="text" id="ipob-sub-extra" name="ipob_sub_extra" value="" tabindex="-1" autocomplete="off">'
		. '</div>'
		. '<label class="ipob-sub-label" for="ipob-sub-email">Email address</label>'
		. '<input type="email" id="ipob-sub-email" name="brief_email" class="signup-input" placeholder="Enter your email address" required autocomplete="email">'
		. '<div class="ipob-sub-consent">'
		. '<input type="checkbox" id="ipob-sub-consent" name="ipob_sub_consent" value="1">'
		. '<label for="ipob-sub-consent">' . esc_html( ipob_mail_sub_consent_text() )
		. ' <a href="' . $privacy . '" rel="nofollow">Privacy Policy</a></label>'
		. '</div>'
		. '<button type="submit" class="btn-signup">Subscribe Free</button>'
		. '<p class="ipob-sub-fine">Weekday mornings at about 07:30 IST. Unsubscribe in one click from any email.</p>'
		. '</form>';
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
	if ( ! is_string( $html ) || false === strpos( $html, 'signup-form-inline' ) || false === strpos( $html, 'brief_email' ) ) {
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

	$email = ipob_mail_normalise( sanitize_email( wp_unslash( (string) $_POST['brief_email'] ) ) );
	$id    = ipob_mail_sub_upsert_pending( $email, ipob_mail_sub_source() );
	if ( ! $id ) {
		ipob_mail_sub_redirect( 'error' );
	}

	ipob_mail_sub_store_consent( $id, ipob_mail_sub_source() );
	update_post_meta( $id, '_ipob_signup_ip_hash', substr( hash( 'sha256', 'ipob-sub-ip:' . $ip ), 0, 32 ) );

	// Already confirmed: treat as success without a second email.
	$post = get_post( $id );
	if ( $post && 'confirmed' === ipob_mail_sub_status( $post ) ) {
		ipob_mail_sub_redirect( 'confirmed' );
	}

	$key = ipob_mail_sub_new_key( $id );
	ipob_mail_sub_send_confirmation( $email, $key );
	ipob_mail_sub_redirect( 'pending' );
}
add_action( 'admin_post_nopriv_ipob_mail_subscribe', 'ipob_mail_sub_handle_signup' );
add_action( 'admin_post_ipob_mail_subscribe', 'ipob_mail_sub_handle_signup' );

// ---- /email/subscribe/confirm/ (GET shows a button, POST confirms) -------------------------------------------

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

		if ( 'POST' === ( $_SERVER['REQUEST_METHOD'] ?? 'GET' ) ) {
			ipob_mail_sub_confirm( $rec );
			ipob_mail_page( 200, 'You are subscribed', '<p>The Morning Brief will reach you on weekday mornings at about 07:30 IST. Unsubscribe in one click from any email.</p>' );
		}

		$self = home_url( '/email/subscribe/confirm/' ) . '?' . http_build_query( array( 'k' => $key, 't' => $sig ) );
		ipob_mail_page(
			200,
			'Confirm your subscription',
			'<p>One click and you are on the list.</p><form method="post" action="' . esc_url( $self ) . '">'
			. '<button type="submit">Confirm subscription</button></form>'
			. '<p>Trouble? Write to <a href="mailto:' . IPOB_MAIL_GRIEVANCE . '">' . IPOB_MAIL_GRIEVANCE . '</a>.</p>'
		);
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
		if ( ! $count_only ) {
			$rows[] = array(
				'email' => $email,
				'since' => (string) get_post_meta( $post->ID, '_ipob_sub_confirmed_at', true ),
			);
		}
	}

	if ( $count_only ) {
		return array(
			'confirmed'    => $confirmed,
			'pending'      => $pending,
			'unsubscribed' => $unsub,
			'active'       => $confirmed,
			'total'        => $confirmed + $pending + $unsub,
		);
	}

	return array( 'subscribers' => $rows, 'count' => $confirmed );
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
