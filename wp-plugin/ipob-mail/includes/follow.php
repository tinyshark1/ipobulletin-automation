<?php
/**
 * "Follow this IPO": a form on each IPO hub (action ipob_hubs_ipo_follow, ipob-hubs 1.1.2+) and under posts tagged
 * with an IPO, shortcode [ipob_follow ipo="delta-foods-ipo"].
 *
 * Double opt-in, no account: the form sends a confirmation email with a signed link (valid 7 days); the follow is
 * stored only after the reader confirms on that page (a POST, so link scanners can't confirm for them).
 * Followers get IPO alerts only for the IPOs they follow (opens / allotment out / listing day), within the same
 * 3-a-day limit; the pipeline reads confirmed follows from GET /ipob/v1/mail-follows (application password).
 * Follows are managed on the preferences page. Unsubscribed or bounced addresses get nothing.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_OPT_FOLLOWS     = 'ipob_mail_follows';
const IPOB_MAIL_FOLLOW_TTL      = 604800;      // confirmation links: 7 days
const IPOB_MAIL_FOLLOW_MAX      = 50;          // IPOs one address can follow
const IPOB_MAIL_FOLLOW_IP_LIMIT = 10;          // follow requests per IP per hour

/** array( hash => array( 'email' => …, 'ipos' => array( slug => confirmed unix time ) ) ) */
function ipob_mail_follows_all() {
	$all = get_option( IPOB_MAIL_OPT_FOLLOWS, array() );
	return is_array( $all ) ? $all : array();
}

/** array( slug => confirmed time ) for one address. */
function ipob_mail_get_follows( $email ) {
	$row = ipob_mail_follows_all()[ ipob_mail_hash( $email ) ] ?? array();
	return is_array( $row['ipos'] ?? null ) ? $row['ipos'] : array();
}

function ipob_mail_set_follow( $email, $slug, $on ) {
	$all  = ipob_mail_follows_all();
	$hash = ipob_mail_hash( $email );
	$row  = $all[ $hash ] ?? array( 'email' => ipob_mail_normalise( $email ), 'ipos' => array() );
	if ( $on ) {
		if ( ! isset( $row['ipos'][ $slug ] ) && count( $row['ipos'] ) >= IPOB_MAIL_FOLLOW_MAX ) {
			return false;
		}
		$row['ipos'][ $slug ] = $row['ipos'][ $slug ] ?? time();
	} else {
		unset( $row['ipos'][ $slug ] );
	}
	if ( $row['ipos'] ) {
		$all[ $hash ] = $row;
	} else {
		unset( $all[ $hash ] );
	}
	update_option( IPOB_MAIL_OPT_FOLLOWS, $all, false );
	return true;
}

/** The ipob_ipo term for a slug, or null (also when ipob-hubs is not active). */
function ipob_mail_ipo_term( $slug ) {
	if ( ! is_string( $slug ) || ! preg_match( '/^[a-z0-9][a-z0-9-]{0,190}-ipo$/', $slug ) || ! taxonomy_exists( 'ipob_ipo' ) ) {
		return null;
	}
	$term = get_term_by( 'slug', $slug, 'ipob_ipo' );
	return $term instanceof WP_Term ? $term : null;
}

function ipob_mail_ipo_name( $slug ) {
	$term = ipob_mail_ipo_term( $slug );
	return $term ? $term->name : ucwords( str_replace( '-', ' ', $slug ) );
}

function ipob_mail_follow_token( $email, $slug, $ts ) {
	return substr( hash_hmac( 'sha256', 'ipob-follow:' . ipob_mail_normalise( $email ) . '|' . $slug . '|' . (int) $ts, ipob_mail_secret() ), 0, 32 );
}

function ipob_mail_b64url( $email ) {
	return rtrim( strtr( base64_encode( ipob_mail_normalise( $email ) ), '+/', '-_' ), '=' );
}

function ipob_mail_follow_confirm_url( $email, $slug, $ts = null ) {
	$ts = $ts ?? time();
	return home_url( '/email/follow/confirm/' ) . '?' . http_build_query(
		array( 'e' => ipob_mail_b64url( $email ), 's' => $slug, 'ts' => $ts, 't' => ipob_mail_follow_token( $email, $slug, $ts ) )
	);
}

/** Signed preferences link (same format as mailer/links.py preferences_url). */
function ipob_mail_preferences_url( $email ) {
	return home_url( '/email/preferences/' ) . '?' . http_build_query( array( 'e' => ipob_mail_b64url( $email ), 't' => ipob_mail_token( $email ) ) );
}

function ipob_mail_privacy_url() {
	$url = function_exists( 'get_privacy_policy_url' ) ? get_privacy_policy_url() : '';
	return $url ?: home_url( '/privacy-policy/' );
}

// ---- form ------------------------------------------------------------------------------------------------------
function ipob_mail_follow_form( $slug, $name = '' ) {
	if ( ! ipob_mail_ipo_term( $slug ) ) {
		return '';
	}
	static $n = 0;
	$n++;
	$name   = $name ?: ipob_mail_ipo_name( $slug );
	$id     = 'ipob-follow-' . $n;
	$return = home_url( add_query_arg( array() ) );
	$css    = 1 === $n ? '<style>.ipob-follow{margin:24px 0;padding:16px;border:1px solid rgba(100,116,139,.35);border-left:4px solid #0ea5e9;border-radius:8px}'
		. '.ipob-follow p{margin:0 0 10px}.ipob-follow-row{display:flex;flex-wrap:wrap;gap:8px}.ipob-follow input[type=email]{flex:1 1 220px;min-width:0;padding:10px;font:inherit;border:1px solid #94a3b8;border-radius:6px}'
		. '.ipob-follow button{padding:10px 16px;font:inherit;font-weight:600;border:0;border-radius:6px;background:#0369a1;color:#fff;cursor:pointer}'
		. '.ipob-follow .ipob-follow-consent{display:flex;gap:8px;align-items:flex-start;margin-top:10px;font-size:14px}.ipob-follow .ipob-follow-consent input{margin-top:4px}'
		. '.ipob-follow-hp{position:absolute!important;left:-9999px!important;width:1px;height:1px;overflow:hidden}</style>' : '';
	return $css . '<form class="ipob-follow" method="post" action="' . esc_url( home_url( '/email/follow/' ) ) . '">'
		. '<p><strong>Follow ' . esc_html( $name ) . '</strong>: get an email when it opens, when allotment is out and on listing day. '
		. 'No account needed, at most 3 emails a day.</p>'
		. '<div class="ipob-follow-row"><label class="screen-reader-text" for="' . esc_attr( $id ) . '">Email address</label>'
		. '<input type="email" id="' . esc_attr( $id ) . '" name="email" required autocomplete="email" placeholder="you@example.com" maxlength="254">'
		. '<button type="submit">Follow this IPO</button></div>'
		. '<input type="hidden" name="ipo" value="' . esc_attr( $slug ) . '"><input type="hidden" name="return" value="' . esc_attr( $return ) . '">'
		. '<div class="ipob-follow-hp" aria-hidden="true"><label>Leave empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>'
		. '<label class="ipob-follow-consent"><input type="checkbox" name="consent" value="1" required> '
		. '<span>I agree that IPO Bulletin may email me about this IPO. I can unfollow or unsubscribe at any time from any email. '
		. '<a href="' . esc_url( ipob_mail_privacy_url() ) . '">Privacy policy</a></span></label>'
		. '</form>';
}

add_shortcode( 'ipob_follow', function ( $atts ) {
	$atts = shortcode_atts( array( 'ipo' => '' ), $atts, 'ipob_follow' );
	return ipob_mail_follow_form( sanitize_title( $atts['ipo'] ) );
} );

// IPO hub pages (ipob-hubs fires this under the hub header).
add_action( 'ipob_hubs_ipo_follow', function ( $term ) {
	if ( $term instanceof WP_Term ) {
		echo ipob_mail_follow_form( $term->slug, $term->name ); // phpcs:ignore WordPress.Security.EscapeOutput -- built with esc_* above
	}
} );

// Posts tagged with an IPO: the form after the article (first IPO tag), unless the post already has the shortcode.
add_filter( 'the_content', function ( $content ) {
	if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() || ! taxonomy_exists( 'ipob_ipo' ) || has_shortcode( $content, 'ipob_follow' ) ) {
		return $content;
	}
	$terms = get_the_terms( get_the_ID(), 'ipob_ipo' );
	if ( ! $terms || is_wp_error( $terms ) ) {
		return $content;
	}
	return $content . ipob_mail_follow_form( $terms[0]->slug, $terms[0]->name );
}, 20 );

// ---- /email/follow/ (POST) and /email/follow/confirm/ ------------------------------------------------------------
function ipob_mail_client_key() {
	return 'ipob_follow_ip_' . substr( hash( 'sha256', ( $_SERVER['REMOTE_ADDR'] ?? '' ) . wp_salt( 'nonce' ) ), 0, 24 ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
}

function ipob_mail_send_follow_confirmation( $email, $slug ) {
	$name    = ipob_mail_ipo_name( $slug );
	$url     = ipob_mail_follow_confirm_url( $email, $slug );
	$subject = 'Confirm: follow ' . $name;
	$html    = '<div style="font:16px/1.6 -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#0f172a;max-width:560px">'
		. '<p>Please confirm that you want emails about <strong>' . esc_html( $name ) . '</strong>: when it opens, when allotment is out and on listing day.</p>'
		. '<p><a href="' . esc_url( $url ) . '" style="display:inline-block;padding:10px 18px;background:#0369a1;color:#fff;border-radius:6px;text-decoration:none;font-weight:600">Confirm follow</a></p>'
		. '<p style="color:#475569;font-size:14px">The link works for 7 days. If you did not ask for this, ignore this email: nothing happens and we will not email you again.</p>'
		. '<p style="color:#475569;font-size:13px">Team IPO Bulletin · Kenduadih, Dhanbad, Jharkhand 828116 · ' . IPOB_MAIL_GRIEVANCE . '</p></div>';
	$headers = array( 'Content-Type: text/html; charset=UTF-8', 'Reply-To: IPO Bulletin <contact@ipobulletin.com>' );
	return wp_mail( $email, $subject, $html, $headers );
}

add_action( 'parse_request', function ( $wp ) {
	$path = trim( (string) $wp->request, '/' );
	if ( 'email/follow' !== $path && 'email/follow/confirm' !== $path ) {
		return;
	}
	nocache_headers();
	header( 'X-Robots-Tag: noindex, nofollow' );
	do_action( 'litespeed_control_set_nocache', 'ipob-mail follow' );
	$post = 'POST' === ( $_SERVER['REQUEST_METHOD'] ?? 'GET' );

	if ( 'email/follow' === $path ) {
		// phpcs:disable WordPress.Security.NonceVerification -- public form on cached pages; double opt-in + rate limit instead
		$email  = isset( $_POST['email'] ) ? ipob_mail_normalise( sanitize_email( wp_unslash( $_POST['email'] ) ) ) : '';
		$slug   = isset( $_POST['ipo'] ) ? sanitize_title( wp_unslash( $_POST['ipo'] ) ) : '';
		$return = isset( $_POST['return'] ) ? wp_validate_redirect( esc_url_raw( wp_unslash( $_POST['return'] ) ), home_url( '/' ) ) : home_url( '/' );
		$trap   = ! empty( $_POST['website'] );
		$agreed = ! empty( $_POST['consent'] );
		// phpcs:enable
		$back = '<p><a href="' . esc_url( $return ) . '">Back to the page</a></p>';
		if ( ! $post ) {
			wp_safe_redirect( home_url( '/ipo/' ) );
			exit;
		}
		$term = ipob_mail_ipo_term( $slug );
		if ( ! $term || ! is_email( $email ) || ! $agreed ) {
			ipob_mail_page( 400, 'Please check the form', '<p>We need a valid email address, the IPO and your consent (the tick box) to send alerts.</p>' . $back );
		}
		$check = '<p>We have sent a link to <strong>' . esc_html( ipob_mail_mask( $email ) ) . '</strong>. Open it to start following <strong>' . esc_html( $term->name )
			. '</strong>. It can take a few minutes; check spam or promotions too.</p>' . $back;
		if ( $trap ) {
			ipob_mail_page( 200, 'Check your inbox', $check );      // bots get the same answer, nothing is sent
		}
		$hits = (int) get_transient( ipob_mail_client_key() );
		if ( $hits >= IPOB_MAIL_FOLLOW_IP_LIMIT ) {
			ipob_mail_page( 429, 'Please try again later', '<p>Too many requests from this connection. Please try again in an hour.</p>' . $back );
		}
		set_transient( ipob_mail_client_key(), $hits + 1, HOUR_IN_SECONDS );
		$resend = 'ipob_follow_sent_' . substr( ipob_mail_hash( $email . '|' . $slug ), 0, 32 );
		if ( ! get_transient( $resend ) && ! isset( ipob_mail_get_follows( $email )[ $slug ] ) ) {
			ipob_mail_send_follow_confirmation( $email, $slug );      // at most one confirmation per address + IPO per hour
			set_transient( $resend, 1, HOUR_IN_SECONDS );
		}
		ipob_mail_page( 200, 'Check your inbox', $check );          // same answer whether or not the address already follows
	}

	// confirm
	$e     = isset( $_GET['e'] ) ? sanitize_text_field( wp_unslash( $_GET['e'] ) ) : '';
	$slug  = isset( $_GET['s'] ) ? sanitize_title( wp_unslash( $_GET['s'] ) ) : '';
	$ts    = isset( $_GET['ts'] ) ? (int) $_GET['ts'] : 0;
	$t     = isset( $_GET['t'] ) ? sanitize_text_field( wp_unslash( $_GET['t'] ) ) : '';
	$b64   = strtr( $e, '-_', '+/' );
	$email = ipob_mail_normalise( (string) base64_decode( $b64 . str_repeat( '=', ( 4 - strlen( $b64 ) % 4 ) % 4 ), true ) );
	$valid = is_email( $email ) && preg_match( '/^[0-9a-f]{32}$/', $t ) && hash_equals( ipob_mail_follow_token( $email, $slug, $ts ), $t );
	$term  = ipob_mail_ipo_term( $slug );
	if ( ! $valid || ! $term ) {
		ipob_mail_page( 400, 'Link not recognised', '<p>This confirmation link is incomplete. Use the Follow form on the IPO page again.</p>' );
	}
	if ( $ts < time() - IPOB_MAIL_FOLLOW_TTL || $ts > time() + 300 ) {
		ipob_mail_page( 410, 'Link expired', '<p>Confirmation links work for 7 days. Use the Follow form on <a href="' . esc_url( get_term_link( $term ) ) . '">the ' . esc_html( $term->name ) . ' page</a> again.</p>' );
	}
	$masked = esc_html( ipob_mail_mask( $email ) );
	$prefs  = '<p><a href="' . esc_url( ipob_mail_preferences_url( $email ) ) . '">Manage what you receive</a></p>';
	if ( isset( ipob_mail_get_follows( $email )[ $slug ] ) ) {
		ipob_mail_page( 200, 'You are following ' . $term->name, '<p><strong>' . $masked . '</strong> already follows this IPO.</p>' . $prefs );
	}
	if ( ! $post ) {
		$self = home_url( '/email/follow/confirm/' ) . '?' . http_build_query( array( 'e' => $e, 's' => $slug, 'ts' => $ts, 't' => $t ) );
		ipob_mail_page( 200, 'Follow ' . $term->name . '?', '<p>Send IPO alerts about <strong>' . esc_html( $term->name ) . '</strong> to <strong>' . $masked . '</strong>?</p>'
			. '<form method="post" action="' . esc_url( $self ) . '"><button type="submit">Yes, follow this IPO</button></form>' );
	}
	if ( ! ipob_mail_set_follow( $email, $slug, true ) ) {
		ipob_mail_page( 409, 'Too many follows', '<p>You can follow up to ' . IPOB_MAIL_FOLLOW_MAX . ' IPOs. Unfollow some on your preferences page first.</p>' . $prefs );
	}
	if ( ipob_mail_is_suppressed( $email ) ) {
		// Confirming a follow is fresh consent for this IPO only: other emails stay off.
		ipob_mail_save_prefs( $email, array(), ipob_mail_get_prefs( $email )['board'] );
		ipob_mail_set_suppressed( $email, false );
	}
	ipob_mail_page( 200, 'You are following ' . $term->name, '<p>Done. <strong>' . $masked . '</strong> will get an email when '
		. esc_html( $term->name ) . ' opens, when allotment is out and on listing day (at most 3 alerts a day).</p>' . $prefs );
}, 0 );

// ---- REST: confirmed follows for the alert pipeline (addresses, so application password only) ---------------------
add_action( 'rest_api_init', function () {
	register_rest_route(
		'ipob/v1',
		'/mail-follows',
		array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
					&& current_user_can( 'edit_posts' );
			},
			'callback'            => function () {
				$out = array();
				foreach ( ipob_mail_follows_all() as $row ) {
					if ( ! empty( $row['email'] ) && ! empty( $row['ipos'] ) ) {
						$out[] = array( 'email' => $row['email'], 'ipos' => array_keys( $row['ipos'] ) );
					}
				}
				$resp = new WP_REST_Response( array( 'follows' => $out, 'count' => count( $out ) ), 200 );
				$resp->header( 'Cache-Control', 'no-store, private' );
				return $resp;
			},
		)
	);
}, 100 );
