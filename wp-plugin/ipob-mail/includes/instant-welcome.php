<?php
/**
 * Instant Day-0 welcome (ipob-mail 1.8.0): sent by WordPress right after a homepage sign-up, instead of waiting for
 * the next welcome-series run. Day 2 / Day 5 stay with the pipeline (tools/welcome_series.py), which reads the
 * same welcome state and so never sends Day 0 twice.
 *
 * Sign-up detection, without depending on the theme's code: a POST that carries an email address and ends in the
 * theme's redirect to "?subscribed=1" (wp_redirect, or a raw Location header seen at shutdown). Themes or plugins can
 * also call do_action( 'ipob_mail_subscribed', $email ). The email goes out after the response has been sent.
 *
 * Content: templates/welcome-day0.json, rendered by the pipeline's own template (tools/build_welcome_template.py)
 * with placeholders for the reader's signed links. From "IPO Bulletin <news@ipobulletin.com>", Reply-To contact@,
 * RFC 8058 List-Unsubscribe headers, plain-text alternative.
 *
 * Guards: the "live" switch (option ipob_mail_live, default on; the pipeline sets it from DIGEST_LIVE),
 * unsubscribed / bounced / paused addresses are skipped, one welcome per address per 24 h, never to an address
 * whose Day 0 is already recorded (or that was already subscribed when the series started).
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_OPT_LIVE    = 'ipob_mail_live';
const IPOB_MAIL_WELCOME_FROM = 'IPO Bulletin <news@ipobulletin.com>';
const IPOB_MAIL_WELCOME_REPLY = 'IPO Bulletin <contact@ipobulletin.com>';

function ipob_mail_live() {
	return '0' !== (string) get_option( IPOB_MAIL_OPT_LIVE, '1' );
}

function ipob_mail_inactive( $email ) {
	$hash = ipob_mail_hash( $email );
	return ipob_mail_is_suppressed( $email )
		|| in_array( $hash, ipob_mail_bounced_hashes(), true )
		|| in_array( $hash, ipob_mail_paused_hashes(), true );
}

function ipob_mail_unsubscribe_url( $email ) {
	return home_url( '/email/unsubscribe/' ) . '?' . http_build_query( array( 'e' => ipob_mail_b64url( $email ), 't' => ipob_mail_token( $email ) ) );
}

/** Same as mailer/links.py share_url() and forward_mailto(). */
function ipob_mail_share_url( $email ) {
	return home_url( '/' ) . '?' . http_build_query( array( 'ref' => ipob_mail_ref_code( $email ), 'utm_source' => 'referral', 'utm_medium' => 'email', 'utm_campaign' => 'forward' ) );
}

function ipob_mail_forward_mailto( $email ) {
	$body = "I read IPO Bulletin's free Morning Brief: IPO dates, an unofficial GMP snapshot and the top stories in five minutes. Thought you might like it: " . ipob_mail_share_url( $email );
	return 'mailto:?subject=' . rawurlencode( 'IPO news in one short morning email' ) . '&body=' . rawurlencode( $body );
}

/**
 * What happened to the last instant welcome for one reader (2.0.6).
 *
 * Stored on the subscriber record so a silent failure can never happen again:
 *   sent | skipped:<reason> | wp_mail_false | template_missing
 * plus the UTC time and, when wp_mail failed, the PHPMailer message (no address, no key).
 */
const IPOB_MAIL_META_WELCOME_RESULT = '_ipob_welcome_last_result';
const IPOB_MAIL_META_WELCOME_AT     = '_ipob_welcome_last_at';
const IPOB_MAIL_META_WELCOME_DETAIL = '_ipob_welcome_last_detail';

function ipob_mail_welcome_result_code( $result, $detail = '' ) {
	$result = (string) $result;
	$result = str_replace( ' ', '_', $result );          // 'skipped:not live' -> 'skipped:not_live'
	$result = str_replace( ':', ':', $result );
	return strtolower( preg_replace( '/[^a-z0-9:_\-]/', '', $result ) );
}

/** Remember the outcome on the subscriber record (address never stored in the result). */
function ipob_mail_welcome_record( $email, $result, $detail = '' ) {
	$result = ipob_mail_welcome_result_code( $result );
	$at     = gmdate( 'c' );
	$GLOBALS['ipob_mail_welcome_last'] = array( 'result' => $result, 'detail' => (string) $detail, 'at' => $at );
	if ( function_exists( 'ipob_mail_sub_find' ) ) {
		$record = ipob_mail_sub_find( $email );
		if ( $record && ! empty( $record->ID ) ) {
			update_post_meta( $record->ID, IPOB_MAIL_META_WELCOME_RESULT, $result );
			update_post_meta( $record->ID, IPOB_MAIL_META_WELCOME_AT, $at );
			update_post_meta( $record->ID, IPOB_MAIL_META_WELCOME_DETAIL, (string) $detail );
		}
	}
	return $result;
}

/** Last recorded outcome for a reader: array( result, at, detail ), or array() when nothing was recorded. */
function ipob_mail_welcome_last( $email ) {
	if ( function_exists( 'ipob_mail_sub_find' ) ) {
		$record = ipob_mail_sub_find( $email );
		if ( $record && ! empty( $record->ID ) ) {
			$result = (string) get_post_meta( $record->ID, IPOB_MAIL_META_WELCOME_RESULT, true );
			if ( '' !== $result ) {
				return array(
					'result' => $result,
					'at'     => (string) get_post_meta( $record->ID, IPOB_MAIL_META_WELCOME_AT, true ),
					'detail' => (string) get_post_meta( $record->ID, IPOB_MAIL_META_WELCOME_DETAIL, true ),
				);
			}
		}
	}
	return array();
}

$GLOBALS['ipob_mail_mail_error']  = '';
$GLOBALS['ipob_mail_welcome_last'] = array();

/** wp_mail() reports failures through this hook; keep the message (without any address) for the record. */
add_action( 'wp_mail_failed', function ( $error ) {
	if ( is_wp_error( $error ) ) {
		$message = (string) $error->get_error_message();
		$message = trim( preg_replace( '/\s+/', ' ', $message ) );
		$GLOBALS['ipob_mail_mail_error'] = substr( $message, 0, 200 );
	}
} );

/** array( subject, html, text ) of Day 0 for one reader, or null when the bundled template is missing. */
function ipob_mail_welcome_day0( $email ) {
	$file = apply_filters( 'ipob_mail_welcome_template_path', dirname( __DIR__ ) . '/templates/welcome-day0.json' );
	$tpl  = is_readable( $file ) ? json_decode( (string) file_get_contents( $file ), true ) : null; // phpcs:ignore WordPress.WP.AlternativeFunctions
	if ( ! is_array( $tpl ) || empty( $tpl['html'] ) ) {
		return null;
	}
	$html = (string) $tpl['html'];
	$text = (string) $tpl['text'];

	// The "read today's top story" block is optional: drop it when there is no published post.
	$top = get_posts( array( 'numberposts' => 1, 'post_status' => 'publish', 'post_type' => 'post' ) );
	if ( empty( $top ) ) {
		$html = preg_replace( '#<!--TOPSTORY-->.*?<!--/TOPSTORY-->#s', '', $html );
		$text = preg_replace( '#<!--TOPSTORY-->.*?<!--/TOPSTORY-->#s', '', $text );
	}

	$urls = array(
		'%%UNSUBSCRIBE_URL%%' => ipob_mail_unsubscribe_url( $email ),
		'%%PREFERENCES_URL%%' => ipob_mail_preferences_url( $email ),
		'%%SHARE_URL%%'       => ipob_mail_share_url( $email ),
		'%%FORWARD_URL%%'     => ipob_mail_forward_mailto( $email ),
		'%%DATA_USE_URL%%'    => home_url( '/email/data-use/' ),
		'%%CONTACT_URL%%'     => home_url( '/contact-us/' ),
		'%%PRIVACY_URL%%'     => ipob_mail_privacy_url(),
		'%%GRIEVANCE%%'       => IPOB_MAIL_GRIEVANCE,
	);

	// Signed partner-management link for this reader (no address in the URL).
	if ( function_exists( 'ipob_mail_sub_find' ) && function_exists( 'ipob_mail_partners_url' ) ) {
		$record = ipob_mail_sub_find( $email );
		$urls['%%PARTNERS_URL%%'] = $record ? ipob_mail_partners_url( $record->ID ) : home_url( '/email/partners/' );
	} else {
		$urls['%%PARTNERS_URL%%'] = home_url( '/email/partners/' );
	}

	$title = ! empty( $top ) ? get_the_title( $top[0]->ID ) : '';
	if ( ! empty( $top ) ) {
		$urls['%%TOP_STORY_URL%%'] = get_permalink( $top[0]->ID );
	}

	return array(
		(string) $tpl['subject'],
		strtr( strtr( $html, array_map( 'esc_attr', $urls ) ), array( '%%TOP_STORY_TITLE%%' => esc_html( $title ) ) ),
		strtr( strtr( $text, $urls ), array( '%%TOP_STORY_TITLE%%' => $title ) ),
	);
}

/** Why an instant welcome would not be sent ('' = send). */
function ipob_mail_welcome_skip_reason( $email ) {
	if ( ! is_email( $email ) ) {
		return 'invalid';
	}
	if ( ! ipob_mail_live() ) {
		return 'not live';
	}
	if ( ipob_mail_inactive( $email ) ) {
		return 'inactive';
	}
	$row = ipob_mail_welcome_state()['rows'][ ipob_mail_hash( $email ) ] ?? null;
	if ( $row && in_array( 0, array_map( 'intval', (array) ( $row['sent'] ?? array() ) ), true ) ) {
		return 'already welcomed';
	}
	if ( get_transient( 'ipob_wel_' . substr( ipob_mail_hash( $email ), 0, 32 ) ) ) {
		return 'rate limited';
	}
	return '';
}

function ipob_mail_send_welcome_now( $email ) {
	$email = ipob_mail_normalise( $email );

	// 2.0.6: every outcome is recorded on the subscriber record, so nothing can fail silently.
	$reason = ipob_mail_welcome_skip_reason( $email );
	if ( '' !== $reason ) {
		ipob_mail_welcome_record( $email, 'skipped:' . $reason );
		return false;
	}

	$hash = ipob_mail_hash( $email );
	$mail = ipob_mail_welcome_day0( $email );
	if ( ! $mail ) {
		ipob_mail_welcome_record( $email, 'template_missing' );
		return false;
	}
	list( $subject, $html, $text ) = $mail;
	$alt = function ( $phpmailer ) use ( $text ) {
		$phpmailer->AltBody = $text; // phpcs:ignore WordPress.NamingConventions.ValidVariableName
	};
	add_action( 'phpmailer_init', $alt );
	$sent = wp_mail(
		$email,
		$subject,
		$html,
		array(
			'Content-Type: text/html; charset=UTF-8',
			'From: ' . IPOB_MAIL_WELCOME_FROM,
			'Reply-To: ' . IPOB_MAIL_WELCOME_REPLY,
			'List-Unsubscribe: <' . ipob_mail_unsubscribe_url( $email ) . '>',
			'List-Unsubscribe-Post: List-Unsubscribe=One-Click',
		)
	);
	remove_action( 'phpmailer_init', $alt );
	if ( $sent ) {
		// The 24 h guard starts only after a real send, so a failed attempt can be retried at once.
		set_transient( 'ipob_wel_' . substr( $hash, 0, 32 ), 1, DAY_IN_SECONDS );
		$w   = ipob_mail_welcome_state();
		$row = $w['rows'][ $hash ] ?? array( 'first' => gmdate( 'Y-m-d', time() + 19800 ), 'sent' => array() );   // IST date
		$row['sent'] = array_values( array_unique( array_merge( array_map( 'intval', (array) $row['sent'] ), array( 0 ) ) ) );
		$w['rows'][ $hash ] = $row;
		update_option( IPOB_MAIL_OPT_WELCOME, $w, false );
		if ( function_exists( 'ipob_mail_count_key' ) ) {
			ipob_mail_count_key( 'sends', 'welcome' );
		}
	} else {
		ipob_mail_count_key( 'send_failures', 'welcome' );
		ipob_mail_welcome_record( $email, 'wp_mail_false', (string) $GLOBALS['ipob_mail_mail_error'] );
	}
	if ( $sent ) {
		ipob_mail_welcome_record( $email, 'sent' );
	}
	return $sent;
}

// ---- sign-up detection --------------------------------------------------------------------------------------------
$GLOBALS['ipob_mail_signup'] = array( 'email' => '', 'confirmed' => false, 'done' => false, 'before' => null );

add_action( 'init', function () {
	if ( 'POST' !== ( $_SERVER['REQUEST_METHOD'] ?? 'GET' ) || ( defined( 'REST_REQUEST' ) && REST_REQUEST && is_user_logged_in() ) ) { // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
		return;
	}
	$found = '';
	array_walk_recursive( $_POST, function ( $v ) use ( &$found ) { // phpcs:ignore WordPress.Security.NonceVerification -- only looking for the address of a sign-up
		if ( ! $found && is_string( $v ) && strlen( $v ) <= 254 && is_email( trim( wp_unslash( $v ) ) ) ) {
			$found = ipob_mail_normalise( wp_unslash( $v ) );
		}
	} );
	$GLOBALS['ipob_mail_signup']['email'] = $found;
	if ( $found && function_exists( 'ipob_mail_subscriber_records' ) ) {   // before the theme handles the form
		$GLOBALS['ipob_mail_signup']['before'] = array_map( function ( $p ) {
			return (int) $p->ID;
		}, ipob_mail_subscriber_records( $found ) );
	}
}, 2 );

add_filter( 'wp_redirect', function ( $location ) {
	if ( $GLOBALS['ipob_mail_signup']['email'] && false !== strpos( (string) $location, 'subscribed=1' ) ) {
		$GLOBALS['ipob_mail_signup']['confirmed'] = true;
	}
	return $location;
}, 99 );

add_action( 'ipob_mail_subscribed', function ( $email ) {
	$GLOBALS['ipob_mail_signup']['email']     = ipob_mail_normalise( $email );
	$GLOBALS['ipob_mail_signup']['confirmed'] = true;
} );

add_action( 'shutdown', function () {
	$s = &$GLOBALS['ipob_mail_signup'];
	if ( ! $s['email'] || $s['done'] ) {
		return;
	}
	if ( ! $s['confirmed'] ) {                                  // theme sent the redirect itself with header()
		foreach ( headers_list() as $h ) {
			if ( 0 === stripos( $h, 'Location:' ) && false !== strpos( $h, 'subscribed=1' ) ) {
				$s['confirmed'] = true;
			}
		}
	}
	if ( ! $s['confirmed'] ) {
		return;
	}
	$s['done'] = true;
	if ( function_exists( 'fastcgi_finish_request' ) ) {         // let the reader's browser go first
		fastcgi_finish_request();
	} elseif ( function_exists( 'litespeed_finish_request' ) ) {
		litespeed_finish_request();
	}
	$re     = function_exists( 'ipob_mail_reactivate_on_signup' ) ? ipob_mail_reactivate_on_signup( $s['email'], $s['before'] ) : array();
	$reason = ipob_mail_welcome_skip_reason( ipob_mail_normalise( $s['email'] ) );
	$sent   = '' === $reason && ipob_mail_send_welcome_now( $s['email'] );
	if ( function_exists( 'ipob_mail_note_signup' ) ) {
		ipob_mail_note_signup( array_merge( $re, array( 'welcome' => $sent ? 'sent' : ( $reason ? 'skipped: ' . $reason : 'send failed' ) ) ) );
	}
}, 1 );

// ---- REST: the pipeline mirrors DIGEST_LIVE here; status for checks --------------------------------------------------
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/mail-settings', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
			'callback'            => function () {
				return array( 'live' => ipob_mail_live(), 'last_signup' => function_exists( 'ipob_mail_last_signup' ) ? (object) ipob_mail_last_signup() : null );
			},
		),
		array(
			'methods'             => 'POST',
			'permission_callback' => function () {
				return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
					&& current_user_can( 'edit_posts' );
			},
			'callback'            => function ( WP_REST_Request $r ) {
				if ( null !== $r['live'] ) {
					update_option( IPOB_MAIL_OPT_LIVE, rest_sanitize_boolean( $r['live'] ) ? '1' : '0', false );
				}
				return array( 'live' => ipob_mail_live() );
			},
		),
	) );
}, 100 );

// ---- read-only "Welcome" column on Email subscribers (2.0.6) -------------------------------------------------------
function ipob_mail_sub_type_name() {
	return defined( 'IPOB_MAIL_SUB_TYPE' ) ? IPOB_MAIL_SUB_TYPE : 'ipob_subscriber';
}

add_filter( 'manage_' . ipob_mail_sub_type_name() . '_posts_columns', function ( $columns ) {
	$out = array();
	foreach ( $columns as $key => $label ) {
		$out[ $key ] = $label;
		if ( 'title' === $key ) {
			$out['ipob_welcome'] = 'Welcome';
		}
	}
	if ( ! isset( $out['ipob_welcome'] ) ) {
		$out['ipob_welcome'] = 'Welcome';
	}
	return $out;
} );

add_action( 'manage_' . ipob_mail_sub_type_name() . '_posts_custom_column', function ( $column, $post_id ) {
	if ( 'ipob_welcome' !== $column ) {
		return;
	}
	$result = (string) get_post_meta( $post_id, IPOB_MAIL_META_WELCOME_RESULT, true );
	if ( '' === $result ) {
		echo '<span style="color:#646970">not recorded</span>';
		return;
	}
	$at     = (string) get_post_meta( $post_id, IPOB_MAIL_META_WELCOME_AT, true );
	$detail = (string) get_post_meta( $post_id, IPOB_MAIL_META_WELCOME_DETAIL, true );
	$colour = 0 === strpos( $result, 'sent' ) ? '#1a7f37' : '#b32d2e';
	echo '<strong style="color:' . esc_attr( $colour ) . '">' . esc_html( $result ) . '</strong>';
	if ( '' !== $at ) {
		echo '<br><span style="color:#646970">' . esc_html( $at ) . ' UTC</span>';
	}
	if ( '' !== $detail ) {
		echo '<br><span style="color:#646970">' . esc_html( $detail ) . '</span>';
	}
}, 10, 2 );
