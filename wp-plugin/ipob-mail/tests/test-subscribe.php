<?php
/**
 * Unit tests for includes/subscribe.php (ipob-mail 2.0.0).
 *
 * Runs the real module against a small in-memory WordPress stub: no WordPress install,
 * no database, no SMTP, and no real email is ever produced (wp_mail is captured).
 *
 *     php wp-plugin/ipob-mail/tests/test-subscribe.php
 *
 * Exit code 0 = every assertion passed.
 */

error_reporting( E_ALL );

define( 'ABSPATH', __DIR__ . '/' );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'MINUTE_IN_SECONDS', 60 );
define( 'DAY_IN_SECONDS', 86400 );

// ---------------------------------------------------------------- stubs ----

$GLOBALS['ipob_t'] = array(
	'posts'      => array(),   // id => object
	'meta'       => array(),   // id => key => value
	'next_id'    => 100,
	'transients' => array(),
	'mails'      => array(),
	'nonce_ok'   => true,
	'redirects'  => array(),
);

function ipob_t_reset() {
	$GLOBALS['ipob_t']['posts']      = array();
	$GLOBALS['ipob_t']['meta']       = array();
	$GLOBALS['ipob_t']['next_id']    = 100;
	$GLOBALS['ipob_t']['transients'] = array();
	$GLOBALS['ipob_t']['mails']      = array();
	$GLOBALS['ipob_t']['redirects']  = array();
}

function add_action( ...$a ) {}
function add_filter( ...$a ) {}
function add_shortcode( ...$a ) {}
function register_post_type( ...$a ) { $GLOBALS['ipob_t']['cpt'] = $a[0]; }
function post_type_exists( $t ) { return ( $GLOBALS['ipob_t']['cpt'] ?? '' ) === $t; }

function get_post_meta( $id, $key = '', $single = false ) {
	return $GLOBALS['ipob_t']['meta'][ $id ][ $key ] ?? '';
}
function update_post_meta( $id, $key, $value ) {
	$GLOBALS['ipob_t']['meta'][ $id ][ $key ] = $value;
	return true;
}
function delete_post_meta( $id, $key ) {
	unset( $GLOBALS['ipob_t']['meta'][ $id ][ $key ] );
	return true;
}

function wp_insert_post( $args, $wp_error = false ) {
	$id = (int) $GLOBALS['ipob_t']['next_id'];
	$GLOBALS['ipob_t']['next_id'] = $id + 1;
	$GLOBALS['ipob_t']['posts'][ $id ] = (object) array(
		'ID'          => $id,
		'post_type'   => $args['post_type'] ?? 'post',
		'post_status' => $args['post_status'] ?? 'draft',
		'post_title'  => $args['post_title'] ?? '',
	);
	return $id;
}
function wp_update_post( $args ) {
	$id = (int) $args['ID'];
	if ( isset( $args['post_status'] ) && isset( $GLOBALS['ipob_t']['posts'][ $id ] ) ) {
		$GLOBALS['ipob_t']['posts'][ $id ]->post_status = $args['post_status'];
	}
	return $id;
}
function get_post( $id ) {
	return $GLOBALS['ipob_t']['posts'][ (int) $id ] ?? null;
}
function wp_error_check( $v ) { return false; }
function is_wp_error( $v ) { return false; }

/** Only the arguments subscribe.php actually uses. */
function get_posts( $args = array() ) {
	$out = array();
	foreach ( $GLOBALS['ipob_t']['posts'] as $p ) {
		if ( isset( $args['post_type'] ) && $p->post_type !== $args['post_type'] ) {
			continue;
		}
		if ( isset( $args['post_status'] ) ) {
			$want = (array) $args['post_status'];
			if ( ! in_array( $p->post_status, $want, true ) ) {
				continue;
			}
		}
		if ( isset( $args['title'] ) && strtolower( $p->post_title ) !== strtolower( $args['title'] ) ) {
			continue;
		}
		if ( isset( $args['meta_key'] ) ) {
			$have = $GLOBALS['ipob_t']['meta'][ $p->ID ][ $args['meta_key'] ] ?? null;
			if ( $have !== ( $args['meta_value'] ?? null ) ) {
				continue;
			}
		}
		$out[] = $p;
	}
	if ( ! empty( $args['numberposts'] ) && $args['numberposts'] > 0 ) {
		$out = array_slice( $out, 0, $args['numberposts'] );
	}
	return $out;
}

function wp_verify_nonce( $nonce, $action ) { return $GLOBALS['ipob_t']['nonce_ok'] ? 1 : false; }
function wp_nonce_field( $action, $name, $referer = true, $echo = true ) {
	$html = '<input type="hidden" name="' . $name . '" value="testnonce">';
	if ( $echo ) {
		echo $html;
	}
	return $html;
}
function wp_unslash( $v ) { return $v; }
function sanitize_text_field( $v ) { return trim( (string) $v ); }
function sanitize_key( $v ) { return strtolower( preg_replace( '/[^a-z0-9_\-]/i', '', (string) $v ) ); }
function sanitize_email( $v ) { return strtolower( trim( (string) $v ) ); }
function is_email( $v ) { return (bool) preg_match( '/^[^@\s]+@[^@\s.]+\.[a-z]{2,}$/i', (string) $v ); }
function esc_url( $v ) { return (string) $v; }
function esc_html( $v ) { return htmlspecialchars( (string) $v, ENT_QUOTES, 'UTF-8' ); }
function esc_attr( $v ) { return htmlspecialchars( (string) $v, ENT_QUOTES, 'UTF-8' ); }
function home_url( $p = '/' ) { return 'https://ipobulletin.com' . $p; }
function admin_url( $p = '' ) { return 'https://ipobulletin.com/wp-admin/' . $p; }
function wp_parse_url( $u, $c = -1 ) { return parse_url( $u, $c ); }

function get_transient( $k ) { return $GLOBALS['ipob_t']['transients'][ $k ] ?? false; }
function set_transient( $k, $v, $t = 0 ) { $GLOBALS['ipob_t']['transients'][ $k ] = $v; return true; }

function wp_mail( $to, $subject, $message, $headers = array() ) {
	$GLOBALS['ipob_t']['mails'][] = array( 'to' => $to, 'subject' => $subject, 'message' => $message, 'headers' => $headers );
	return true;
}
function wp_safe_redirect( $url ) { $GLOBALS['ipob_t']['redirects'][] = $url; return true; }
function nocache_headers() {}
function status_header( $c ) {}

// Functions the main plugin provides and subscribe.php calls.
function ipob_mail_normalise( $e ) { return strtolower( trim( (string) $e ) ); }
function ipob_mail_secret() { return 'unit-test-secret-0123456789abcdef'; }
function ipob_mail_is_suppressed( $e ) { return in_array( ipob_mail_normalise( $e ), $GLOBALS['ipob_t']['suppressed'] ?? array(), true ); }
function ipob_mail_privacy_url() { return 'https://ipobulletin.com/privacy-policy/'; }
function ipob_mail_page( $status, $title, $body ) {
	$GLOBALS['ipob_t']['pages'][] = array( 'status' => $status, 'title' => $title, 'body' => $body );
	throw new RuntimeException( 'ipob_mail_page' );   // the real one exits
}
define( 'IPOB_MAIL_GRIEVANCE', 'grievance@ipobulletin.com' );

require_once __DIR__ . '/../includes/subscribe.php';

// ------------------------------------------------------------ assertions ----

$fail = 0;
function ok( $label, $cond, $detail = '' ) {
	global $fail;
	if ( $cond ) {
		echo "PASS  {$label}\n";
	} else {
		$fail++;
		echo "FAIL  {$label}" . ( $detail ? "  ({$detail})" : '' ) . "\n";
	}
}

/** A valid submission. */
function sub_post( $over = array() ) {
	return array_merge(
		array(
			'brief_email'    => 'Reader.One@Example.com',
			'ipob_sub_token' => ipob_mail_sub_form_token(),
			'ipob_sub_consent' => '1',
		),
		$over
	);
}

// 1. validation -----------------------------------------------------------------------------------------------
ipob_t_reset();
ok( 'valid submission passes', '' === ipob_mail_sub_validate( sub_post(), '1.2.3.4' ) );
ok( 'honeypot is rejected', 'honeypot' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_extra' => 'x' ) ), '1.2.3.5' ) );
ok( 'missing consent is rejected', 'consent' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_consent' => '' ) ), '1.2.3.6' ) );
ok( 'bad address is rejected', 'email' === ipob_mail_sub_validate( sub_post( array( 'brief_email' => 'not-an-address' ) ), '1.2.3.7' ) );
ok( 'a blank token is rejected', 'token' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => '' ) ), '1.2.3.8' ) );

// FIX 1: the token survives page cache. Minted 5 days ago it still works; 10 days is dead.
$now  = 1800000000;
$t5   = ipob_mail_sub_form_token( $now - 5 * DAY_IN_SECONDS );
$t10  = ipob_mail_sub_form_token( $now - 10 * DAY_IN_SECONDS );
ok( 'a token minted 5 days ago still passes', '' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => $t5 ) ), '1.2.3.9', $now ) );
ok( 'a token minted 10 days ago is refused', 'token' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => $t10 ) ), '1.2.3.9', $now ) );
ok( 'a tampered token is refused', 'token' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => str_replace( '.', '.f', $t5 ) ) ), '1.2.3.9', $now ) );
ok( 'a token with a forged day is refused', 'token' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => ( intdiv( $now, DAY_IN_SECONDS ) + 40 ) . '.' . substr( ipob_mail_sub_form_sig( intdiv( $now, DAY_IN_SECONDS ) ), 0, 32 ) ) ), '1.2.3.9', $now ) );

// FIX 2: the client IP cannot be chosen by the visitor.
ok( 'direct public address is used as-is',
	'203.0.113.9' === ipob_mail_sub_client_ip( array( 'REMOTE_ADDR' => '203.0.113.9' ) ) );
ok( 'behind a proxy the CF header is used',
	'198.51.100.7' === ipob_mail_sub_client_ip( array( 'REMOTE_ADDR' => '10.0.0.5', 'HTTP_CF_CONNECTING_IP' => '198.51.100.7' ) ) );
ok( 'a spoofed CF header on a direct request is ignored',
	'203.0.113.9' === ipob_mail_sub_client_ip( array( 'REMOTE_ADDR' => '203.0.113.9', 'HTTP_CF_CONNECTING_IP' => '1.1.1.1' ) ) );
ok( 'behind a proxy the first X-Forwarded-For entry is used',
	'198.51.100.8' === ipob_mail_sub_client_ip( array( 'REMOTE_ADDR' => '192.168.1.2', 'HTTP_X_FORWARDED_FOR' => '198.51.100.8, 10.0.0.1' ) ) );
ok( 'an invalid header falls back to REMOTE_ADDR',
	'10.0.0.5' === ipob_mail_sub_client_ip( array( 'REMOTE_ADDR' => '10.0.0.5', 'HTTP_CF_CONNECTING_IP' => 'not-an-ip', 'HTTP_X_FORWARDED_FOR' => 'also-bad' ) ) );
ok( 'no headers at all still yields an address',
	'0.0.0.0' === ipob_mail_sub_client_ip( array() ) );

ipob_t_reset();
$codes = array();
for ( $i = 0; $i < 4; $i++ ) {
	$codes[] = ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => ipob_mail_sub_form_token( 1000 ) ) ), '9.9.9.9', 1000 );
}
ok( 'first three attempts in an hour are allowed', array( '', '', '' ) === array_slice( $codes, 0, 3 ), implode( ',', $codes ) );
ok( 'the fourth attempt in the same hour is rate limited', 'rate' === $codes[3], implode( ',', $codes ) );

// 2. record + consent proof -----------------------------------------------------------------------------------
ipob_t_reset();
$id = ipob_mail_sub_upsert_pending( 'Reader.One@Example.com', 'footer-form:home' );
ipob_mail_sub_store_consent( $id, 'footer-form:home', 1790000000 );
ok( 'a record is created', $id > 0 );
ok( 'the address is stored normalised', 'reader.one@example.com' === get_post_meta( $id, 'subscriber_email' ) );
ok( 'the record starts pending', 'pending' === ipob_mail_sub_status( get_post( $id ) ) );
ok( 'consent wording is stored verbatim', ipob_mail_sub_consent_text() === get_post_meta( $id, '_ipob_consent_text' ) );
ok( 'consent version is stored', '2026-10-24' === get_post_meta( $id, '_ipob_consent_version' ) );
ok( 'consent time is stored as UTC ISO-8601', gmdate( 'c', 1790000000 ) === get_post_meta( $id, '_ipob_consent_at' ), (string) get_post_meta( $id, '_ipob_consent_at' ) );
ok( 'consent source is stored', 'footer-form:home' === get_post_meta( $id, '_ipob_consent_source' ) );

// Signing up again must not create a second record for the same address.
$again = ipob_mail_sub_upsert_pending( 'reader.one@example.com', 'footer-form:home' );
ok( 'a repeat sign-up reuses the same record', $again === $id );

// 3. confirmation link carries no address ---------------------------------------------------------------------
$key = ipob_mail_sub_new_key( $id, 1000 );
$url = ipob_mail_sub_confirm_url( $key );
ok( 'confirmation URL contains no @ (no address)', false === strpos( $url, '@' ), $url );
ok( 'confirmation URL contains no brief_email parameter', false === strpos( $url, 'brief_email' ), $url );
ok( 'confirmation key is 32 hex chars', (bool) preg_match( '/^[0-9a-f]{32}$/', $key ), $key );

$rec = ipob_mail_sub_find_by_key( $key, ipob_mail_sub_key_sig( $key ), 1000 + 60 );
ok( 'a valid key resolves the record', $rec && (int) $rec->ID === $id );
ok( 'a tampered signature is refused', null === ipob_mail_sub_find_by_key( $key, str_repeat( 'a', 32 ), 1000 + 60 ) );
ok( 'an unknown key is refused', null === ipob_mail_sub_find_by_key( str_repeat( 'b', 32 ), ipob_mail_sub_key_sig( str_repeat( 'b', 32 ) ), 1000 ) );
ok( 'an expired key is refused', null === ipob_mail_sub_find_by_key( $key, ipob_mail_sub_key_sig( $key ), 1000 + IPOB_MAIL_SUB_TTL + 1 ) );

// 4. confirm / unsubscribe state machine ----------------------------------------------------------------------
ipob_mail_sub_confirm( get_post( $id ), 2000 );
ok( 'confirming sets the status to confirmed', 'confirmed' === ipob_mail_sub_status( get_post( $id ) ) );
ok( 'confirming publishes the record', 'publish' === get_post( $id )->post_status );
ok( 'confirming clears the key (single use)', '' === get_post_meta( $id, '_ipob_sub_key' ) );
ok( 'confirmation time is stored', '' !== (string) get_post_meta( $id, '_ipob_sub_confirmed_at' ) );
ok( 'a used key no longer resolves', null === ipob_mail_sub_find_by_key( $key, ipob_mail_sub_key_sig( $key ), 2100 ) );

// 5. payload: what the Morning Brief reads --------------------------------------------------------------------
ipob_t_reset();
$legacy = wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'post_title' => 'legacy@example.com' ) );
$new    = wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'post_title' => 'new@example.com' ) );
update_post_meta( $new, '_ipob_sub_status', 'confirmed' );
$pend   = wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'pending', 'post_title' => 'pending@example.com' ) );
$gone   = wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'post_title' => 'gone@example.com' ) );
update_post_meta( $gone, '_ipob_sub_status', 'unsubscribed' );
$GLOBALS['ipob_t']['suppressed'] = array( 'new@example.com' );

$payload = ipob_mail_subscribers_payload( false );
$emails  = array_column( $payload['subscribers'], 'email' );
ok( 'legacy publish record is returned (no status meta)', in_array( 'legacy@example.com', $emails, true ), implode( ',', $emails ) );
ok( 'a pending sign-up is NOT returned', ! in_array( 'pending@example.com', $emails, true ), implode( ',', $emails ) );
ok( 'an unsubscribed record is NOT returned', ! in_array( 'gone@example.com', $emails, true ), implode( ',', $emails ) );
ok( 'a suppressed address is skipped even when confirmed', ! in_array( 'new@example.com', $emails, true ), implode( ',', $emails ) );
ok( 'payload shape matches what mailer/subscribers.py parses', isset( $payload['subscribers'] ) && is_array( $payload['subscribers'] ) );

$counts = ipob_mail_subscribers_payload( true );
ok( 'count-only payload has the documented keys', array( 'confirmed', 'pending', 'unsubscribed', 'active', 'total' ) === array_keys( $counts ), implode( ',', array_keys( $counts ) ) );
ok( 'count-only payload contains no addresses', false === strpos( json_encode( $counts ), '@' ), (string) json_encode( $counts ) );
ok( 'counts add up', 1 === $counts['confirmed'] && 1 === $counts['pending'] && 1 === $counts['unsubscribed'] && 3 === $counts['total'], json_encode( $counts ) );

// 6. redirects never carry an address -------------------------------------------------------------------------
ok( 'pending redirect is ?brief=pending only', 'https://ipobulletin.com/?brief=pending' === ipob_mail_sub_redirect_target( 'pending' ) );
ok( 'an unknown code falls back to error', 'https://ipobulletin.com/?brief=error' === ipob_mail_sub_redirect_target( 'reader@example.com' ) );

// 7. the form -------------------------------------------------------------------------------------------------
$form = ipob_mail_signup_form_html();
ok( 'the form posts (no GET)', false !== strpos( $form, 'method="post"' ) && false === strpos( $form, 'method="get"' ) );
ok( 'the form carries a cache-safe token (no nonce)', false !== strpos( $form, 'ipob_sub_token' ) && false === strpos( $form, 'ipob_sub_nonce' ) );
ok( 'the form carries the honeypot', false !== strpos( $form, 'ipob_sub_extra' ) );
ok( 'the form posts to admin-post.php with the action', false !== strpos( $form, 'admin-post.php' ) && false !== strpos( $form, 'ipob_mail_subscribe' ) );
ok( 'consent is unticked by default', false === strpos( $form, 'ipob_sub_consent" value="1" checked' ) && false !== strpos( $form, 'name="ipob_sub_consent"' ) );
ok( 'consent links to the privacy policy', false !== strpos( $form, 'privacy-policy' ) );
ok( 'the promise matches the 07:30 IST schedule', false !== strpos( $form, '07:30 IST' ) && false === strpos( $form, '8:00 AM' ) );
ok( 'the form itself carries no address', false === strpos( $form, '@' ) );

// 8. the in-place replacement of the old theme form -----------------------------------------------------------
$old_form = '<div class="morning-brief-banner"><form class="signup-form-inline" action="https://ipobulletin.com/" method="get">'
	. '<input type="email" name="brief_email" class="signup-input" required><button class="btn-signup">Subscribe Free</button></form></div>';
$page   = '<html><body>' . $old_form . '<form class="search-form" method="get"><input name="s"></form></body></html>';
$plain  = '<html><body><form class="search-form" method="get"><input name="s"></form></body></html>';
$after  = ipob_mail_sub_rewrite_form( $page );
ok( 'the GET sign-up form is replaced', false === strpos( $after, 'method="get">' ) || false === strpos( $after, 'name="brief_email" class="signup-input" required' ) );
ok( 'the replacement form is present', false !== strpos( $after, 'ipob-sub-form' ) );
ok( 'other forms are left alone', false !== strpos( $after, 'class="search-form"' ) );
ok( 'the rewrite is idempotent', $after === ipob_mail_sub_rewrite_form( $after ) );
ok( 'a page without the banner is untouched', $plain === ipob_mail_sub_rewrite_form( $plain ) );

// 9. unsubscribe keeps the store in step ----------------------------------------------------------------------
ipob_t_reset();
$u = ipob_mail_sub_upsert_pending( 'bye@example.com', 'footer-form:home' );
do_action_test( 'ipob_mail_unsubscribed', 'bye@example.com' );
ok( 'unsubscribe marks the record unsubscribed', 'unsubscribed' === get_post_meta( $u, '_ipob_sub_status' ) );

function do_action_test( $hook, $arg ) {
	if ( 'ipob_mail_unsubscribed' === $hook ) {
		ipob_mail_sub_mark_unsubscribed( $arg );
	}
}

echo "\n" . ( 0 === $fail ? 'ALL TESTS PASSED' : $fail . ' TEST(S) FAILED' ) . "\n";
exit( 0 === $fail ? 0 : 1 );
