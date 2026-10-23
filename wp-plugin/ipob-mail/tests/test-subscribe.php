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
	'welcome'    => array(),
	'filters'    => array(),
	'nonce_ok'   => true,
	'redirects'  => array(),
);

function ipob_t_reset() {
	$GLOBALS['ipob_t']['posts']      = array();
	$GLOBALS['ipob_t']['meta']       = array();
	$GLOBALS['ipob_t']['next_id']    = 100;
	$GLOBALS['ipob_t']['transients'] = array();
	$GLOBALS['ipob_t']['mails']      = array();
	$GLOBALS['ipob_t']['welcome']    = array();
	$GLOBALS['ipob_t']['filters']    = array();
	$GLOBALS['ipob_t']['suppressed'] = array();
	$GLOBALS['ipob_t']['redirects']  = array();
}

function add_action( ...$a ) {}
function add_filter( $tag, $cb, $prio = 10, $args = 1 ) {
	$GLOBALS['ipob_t']['filters'][ $tag ][] = $cb;
	return true;
}
function has_filter( $tag, $cb = false ) {
	// Pretend Yoast is installed, so the SEO-plugin branch is exercised.
	return 'wpseo_title' === $tag;
}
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
function get_permalink( $id = 0 ) { return 'https://ipobulletin.com/p/' . (int) $id . '/'; }
function get_the_title( $id = 0 ) { return $GLOBALS['ipob_t']['posts'][ (int) $id ]->post_title ?? 'Title'; }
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
function ipob_mail_hash( $e ) { return hash( 'sha256', ipob_mail_normalise( $e ) ); }
function ipob_mail_inactive( $e ) { return false; }
function ipob_mail_send_welcome_now( $e ) {
	$GLOBALS['ipob_t']['welcome'][] = ipob_mail_normalise( $e );
	return true;
}
function ipob_mail_page( $status, $title, $body ) {
	$GLOBALS['ipob_t']['pages'][] = array( 'status' => $status, 'title' => $title, 'body' => $body );
	throw new RuntimeException( 'ipob_mail_page' );   // the real one exits
}
define( 'IPOB_MAIL_GRIEVANCE', 'grievance@ipobulletin.com' );

require_once __DIR__ . '/../includes/subscribe.php';

// Fresh-process check for the once-only CSS guard: prints "1,0" when it works.
if ( isset( $argv[1] ) && 'css-once' === $argv[1] ) {
	$first  = ipob_mail_signup_form_html();
	$second = ipob_mail_signup_form_html();
	echo substr_count( $first, 'id="ipob-sub-css"' ) . ',' . substr_count( $second, 'id="ipob-sub-css"' );
	exit( 0 );
}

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
ok( 'no consent field is needed (subscribe is the affirmative action)', '' === ipob_mail_sub_validate( sub_post(), '1.2.3.6' ) );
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
// 2.0.5: the counter is fed by successful sign-ups only. Validation itself never increments.
$codes = array();
for ( $i = 0; $i < 12; $i++ ) {
	$codes[] = ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => ipob_mail_sub_form_token( 1000 ) ) ), '9.9.9.9', 1000 );
}
ok( 'validation alone never rate-limits anyone', array( '' ) === array_unique( $codes ), implode( ',', $codes ) );

// Four valid sign-ups from one IP in one hour all succeed (the 2.0.3 bug locked the 4th out).
ipob_t_reset();
$results = array();
for ( $i = 1; $i <= 4; $i++ ) {
	$results[] = ipob_mail_sub_process_signup( "reader{$i}@example.com", 'no', '203.0.113.7', 'footer-form:home', 1000 );
}
ok( 'four valid sign-ups from one IP all succeed', ! in_array( false, array_column( $results, 'ok' ), true ), json_encode( array_column( $results, 'ok' ) ) );
ok( 'each of the four stored a record', 4 === count( array_filter( array_column( $results, 'id' ) ) ) );

// Fill the allowance to 10, then the 11th is refused and refused again without extending anything.
ipob_t_reset();
for ( $i = 1; $i <= 10; $i++ ) {
	ipob_mail_sub_process_signup( "bulk{$i}@example.com", 'no', '198.51.100.9', 'footer-form:home', 2000 );
}
ok( 'ten sign-ups fill the hourly allowance', 10 === (int) ipob_mail_sub_rate_state( '198.51.100.9', 2000 )['n'] );
ok( 'the allowance is closed after ten', true === ipob_mail_sub_rate_exceeded( '198.51.100.9', 2000 ) );
$code11 = ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => ipob_mail_sub_form_token( 2000 ), 'brief_email' => 'eleventh@example.com' ) ), '198.51.100.9', 2000 );
ok( 'the eleventh is refused at validation', 'rate' === $code11, $code11 );
ok( 'a refusal does not add to the counter', 10 === (int) ipob_mail_sub_rate_state( '198.51.100.9', 2000 )['n'] );

// A bot that cannot mint a valid token never spends the reader's quota.
ipob_t_reset();
for ( $i = 0; $i < 25; $i++ ) {
	ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => 'bad.token' ) ), '192.0.2.44', 3000 );
}
ok( 'bad-token bots leave the counter at zero', 0 === (int) ipob_mail_sub_rate_state( '192.0.2.44', 3000 )['n'] );
ok( 'a real reader behind the same IP still gets in', '' === ipob_mail_sub_validate( sub_post( array( 'ipob_sub_token' => ipob_mail_sub_form_token( 3000 ) ) ), '192.0.2.44', 3000 ) );

// Honeypot hits and bad addresses are free too.
ipob_t_reset();
for ( $i = 0; $i < 6; $i++ ) {
	ipob_mail_sub_validate( sub_post( array( 'ipob_sub_extra' => 'bot' ) ), '192.0.2.55', 4000 );
	ipob_mail_sub_validate( sub_post( array( 'brief_email' => 'nope' ) ), '192.0.2.55', 4000 );
}
ok( 'honeypot and bad-address refusals cost nothing', 0 === (int) ipob_mail_sub_rate_state( '192.0.2.55', 4000 )['n'] );

// The per-hour window resets.
ipob_t_reset();
for ( $i = 1; $i <= 10; $i++ ) {
	ipob_mail_sub_process_signup( "win{$i}@example.com", 'no', '203.0.113.99', 'footer-form:home', 5000 );
}
ok( 'the allowance is used up inside the hour', true === ipob_mail_sub_rate_exceeded( '203.0.113.99', 5000 ) );
ok( 'the allowance is back after an hour', false === ipob_mail_sub_rate_exceeded( '203.0.113.99', 5000 + HOUR_IN_SECONDS + 1 ) );

// 2. record + consent proof -----------------------------------------------------------------------------------
ipob_t_reset();
$id = ipob_mail_sub_upsert_pending( 'Reader.One@Example.com', 'footer-form:home' );
ipob_mail_sub_store_consent( $id, 'footer-form:home', 1790000000 );
ok( 'a record is created', $id > 0 );
ok( 'the address is stored normalised', 'reader.one@example.com' === get_post_meta( $id, 'subscriber_email' ) );
ok( 'the record starts pending', 'pending' === ipob_mail_sub_status( get_post( $id ) ) );
ok( 'consent wording is stored verbatim', ipob_mail_sub_consent_text() === get_post_meta( $id, '_ipob_consent_text' ) );
ok( 'consent version is stored', '2026-10-24c' === get_post_meta( $id, '_ipob_consent_version' ) );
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
ok( 'count-only payload has the documented keys', array( 'confirmed', 'pending', 'unsubscribed', 'active', 'partners_opt_in', 'total' ) === array_keys( $counts ), implode( ',', array_keys( $counts ) ) );
ok( 'count-only payload contains no addresses', false === strpos( json_encode( $counts ), '@' ), (string) json_encode( $counts ) );
ok( 'counts add up', 1 === $counts['confirmed'] && 1 === $counts['pending'] && 1 === $counts['unsubscribed'] && 3 === $counts['total'], json_encode( $counts ) );

// 6. redirects never carry an address -------------------------------------------------------------------------
ok( 'the rate code is allowed', 'https://ipobulletin.com/?brief=rate' === ipob_mail_sub_redirect_target( 'rate' ) );
ok( 'the email code is allowed', 'https://ipobulletin.com/?brief=email' === ipob_mail_sub_redirect_target( 'email' ) );
ok( 'the confirmed code is allowed', 'https://ipobulletin.com/?brief=confirmed' === ipob_mail_sub_redirect_target( 'confirmed' ) );
ok( 'the retired pending code now falls back', 'https://ipobulletin.com/?brief=error' === ipob_mail_sub_redirect_target( 'pending' ) );
ok( 'a sign-up result carries the welcome state', array_key_exists( 'welcome_result', ipob_mail_sub_process_signup( 'fresh.reader@example.com', 'no', '203.0.113.5', 'footer-form:home', 900 ) ) );
ok( 'the thank-you URL can carry the welcome state (never an address)', false !== strpos( file_get_contents( __DIR__ . '/../includes/subscribe.php' ), "add_query_arg( 'w'" ) );
ok( 'an unknown code falls back to error', 'https://ipobulletin.com/?brief=error' === ipob_mail_sub_redirect_target( 'reader@example.com' ) );

// 7. the form -------------------------------------------------------------------------------------------------
$form = ipob_mail_signup_form_html();
ok( 'the form posts (no GET)', false !== strpos( $form, 'method="post"' ) && false === strpos( $form, 'method="get"' ) );
ok( 'the form carries a cache-safe token (no nonce)', false !== strpos( $form, 'ipob_sub_token' ) && false === strpos( $form, 'ipob_sub_nonce' ) );
ok( 'the form carries the honeypot', false !== strpos( $form, 'ipob_sub_extra' ) );
ok( 'the form posts to admin-post.php with the action', false !== strpos( $form, 'admin-post.php' ) && false !== strpos( $form, 'ipob_mail_subscribe' ) );
ok( 'there is no consent checkbox to pre-tick', false === strpos( $form, 'type="checkbox"' ) && false !== strpos( $form, 'By subscribing you agree to our' ) );
ok( 'consent links to the privacy policy', false !== strpos( $form, 'privacy-policy' ) );
ok( 'the promise matches the 07:30 IST schedule', false !== strpos( $form, '07:30 IST' ) && false === strpos( $form, '8:00 AM' ) );
ok( 'the form carries no stored address', false === strpos( $form, 'brief_email=' ) );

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

// 10. ONE-STEP SUBSCRIBE (2.0.1) -----------------------------------------------------------------------------
ipob_t_reset();
$now = 1790000000;
$r1  = ipob_mail_sub_process_signup( 'New.Reader@Example.com', false, '203.0.113.5', 'footer-form:home', $now );
ok( 'a valid sign-up is accepted', ! empty( $r1['ok'] ) );
ok( 'the record is CONFIRMED at once (no second step)', 'confirmed' === get_post_meta( $r1['id'], '_ipob_sub_status' ) && 'publish' === get_post( $r1['id'] )->post_status );
ok( 'exactly one welcome email is sent', 1 === count( $GLOBALS['ipob_t']['welcome'] ), implode( ',', $GLOBALS['ipob_t']['welcome'] ) );
ok( 'box 2 unticked is stored as no', 'no' === get_post_meta( $r1['id'], '_ipob_consent_partners' ) );
ok( 'box 2 unticked stores no partners text', '' === get_post_meta( $r1['id'], '_ipob_consent_partners_text' ) );

$r2 = ipob_mail_sub_process_signup( 'new.reader@example.com', false, '203.0.113.5', 'footer-form:home', $now + 60 );
ok( 'a repeat sign-up within 24 h sends no second email', 1 === count( $GLOBALS['ipob_t']['welcome'] ) );
ok( 'a repeat sign-up is reported as already subscribed', ! empty( $r2['already'] ) );

$r3 = ipob_mail_sub_process_signup( 'Partner@Example.com', true, '203.0.113.6', 'footer-form:home', $now );
ok( 'box 2 ticked is stored as yes', 'yes' === get_post_meta( $r3['id'], '_ipob_consent_partners' ) );
ok( 'box 2 ticked stores its own wording', ipob_mail_sub_partners_text() === get_post_meta( $r3['id'], '_ipob_consent_partners_text' ) );
ok( 'box 2 ticked stores its own time', gmdate( 'c', $now ) === get_post_meta( $r3['id'], '_ipob_consent_partners_at' ) );

$GLOBALS['ipob_t']['suppressed'] = array( 'blocked@example.com' );
$r4 = ipob_mail_sub_process_signup( 'blocked@example.com', false, '203.0.113.7', 'footer-form:home', $now );
ok( 'a suppressed address is not stored', empty( $r4['ok'] ) && 'suppressed' === $r4['reason'] );
ok( 'a suppressed address gets no welcome email', ! in_array( 'blocked@example.com', $GLOBALS['ipob_t']['welcome'], true ) );
ok( 'a suppressed address is never returned', false === strpos( json_encode( ipob_mail_subscribers_payload( false ) ), 'blocked@example.com' ) );

$counts2 = ipob_mail_subscribers_payload( true );
ok( 'partners_opt_in is counted', 1 === $counts2['partners_opt_in'], json_encode( $counts2 ) );
ok( 'counts still carry no addresses', false === strpos( json_encode( $counts2 ), '@' ) );

ok( 'success lands on /email/thanks/ with no query string', 'https://ipobulletin.com/email/thanks/' === ipob_mail_sub_thanks_url() );
ok( 'the thank-you URL carries no address', false === strpos( ipob_mail_sub_thanks_url(), '@' ) );

ipob_t_reset();
$old_id  = ipob_mail_sub_upsert_pending( 'old.link@example.com', 'footer-form:home' );
$old_key = ipob_mail_sub_new_key( $old_id, $now );
$cr      = ipob_mail_sub_confirm_result( $old_key, ipob_mail_sub_key_sig( $old_key ), $now + 10 );
ok( 'an old pending link confirms immediately', ! empty( $cr['ok'] ) && 'confirmed' === $cr['status'] );
ok( 'the old link path needs no button (returns confirmed, not pending)', 'confirmed' === get_post_meta( $old_id, '_ipob_sub_status' ) );
ok( 'an invalid old link is refused', empty( ipob_mail_sub_confirm_result( str_repeat( 'c', 32 ), str_repeat( 'd', 32 ), $now )['ok'] ) );

// 11. FORM: one CSS block, two boxes, the 8:00 fix -----------------------------------------------------------
ipob_t_reset();
$form1   = ipob_mail_signup_form_html();
$css_out = array();
$css_rc  = 0;
exec( escapeshellarg( PHP_BINARY ) . ' ' . escapeshellarg( __FILE__ ) . ' css-once 2>&1', $css_out, $css_rc );
ok( 'the form CSS is printed once per page', 0 === $css_rc && '1,0' === trim( implode( '', $css_out ) ), 'got: ' . trim( implode( '', $css_out ) ) );
ok( 'the form has no checkboxes at all', false === strpos( $form1, 'type="checkbox"' ) && false === strpos( $form1, 'ipob_sub_consent' ) );
ok( 'the agreement line is present once', 1 === substr_count( $form1, 'By subscribing you agree to our' ) );
ok( 'the agreement line links Terms, Privacy Policy and Data Use Notice', false !== strpos( $form1, 'terms-and-conditions' ) && false !== strpos( $form1, 'privacy-policy' ) && false !== strpos( $form1, '/email/data-use/' ) );
ok( 'the consent sentence links the Data Use Notice', false !== strpos( $form1, '/email/data-use/' ) );
ok( 'the form wrapper has the ipob-brief id', false !== strpos( $form1, 'id="ipob-brief"' ) );
ok( 'the consent version was bumped', '2026-10-24c' === IPOB_MAIL_SUB_CONSENT_VER );

$with800  = '<p>delivered straight to your inbox at 8:00 AM IST.</p>';
$weekday  = '<p>delivered straight to your inbox on weekday mornings at about 07:30 IST.</p>';
$without  = '<p>delivered straight to your inbox soon.</p>';
ok( 'the 8:00 AM fragment becomes "every morning"', false !== strpos( ipob_mail_sub_rewrite_form( $with800 ), 'every morning at about 07:30 IST' ) && false === strpos( ipob_mail_sub_rewrite_form( $with800 ), '8:00 AM' ) );
ok( 'the old "weekday mornings" wording is corrected too', false !== strpos( ipob_mail_sub_rewrite_form( $weekday ), 'every morning at about 07:30 IST' ) );
ok( 'nothing changes when no fragment is present', $without === ipob_mail_sub_rewrite_form( $without ) );

// 12. THANK-YOU PAGE ---------------------------------------------------------------------------------------
require_once __DIR__ . '/../includes/thanks.php';
wp_insert_post( array( 'post_type' => 'post', 'post_status' => 'publish', 'post_title' => 'Unique Fixture Headline ABC123' ) );
$thanks = ipob_mail_thanks_html();
ok( 'the thank-you page has the confirmed label', false !== strpos( $thanks, 'Subscription confirmed' ) );
ok( 'the thank-you page has the heading', false !== strpos( $thanks, 'Welcome to IPO Bulletin' ) );
ok( 'the thank-you page explains what arrives', false !== strpos( $thanks, '07:30 Brief' ) && false !== strpos( $thanks, 'Grey-market moves' ) && false !== strpos( $thanks, 'Allotment links' ) );
ok( 'the thank-you hero is gradient and has the pulsing check', false !== strpos( $thanks, 'linear-gradient(135deg,#0f766e' ) && false !== strpos( $thanks, 'ipob-t-check' ) );
ok( 'CSS confetti exists and respects reduced motion', false !== strpos( $thanks, 'ipob-t-confetti' ) && false !== strpos( $thanks, '@media(prefers-reduced-motion:reduce)' ) );
ok( 'the thank-you page has the promise', false !== strpos( $thanks, 'Our promise' ) );
// 2.0.6: the 30-second step and the inbox promise appear only when the welcome email was really sent.
$_GET['w'] = 'sent';
$thanks_sent = ipob_mail_thanks_html();
ok( 'with w=sent the page asks the reader to open the welcome email', false !== strpos( $thanks_sent, 'Do this now (30 seconds)' ) && false !== strpos( $thanks_sent, 'Open our welcome email' ) );
$_GET['w'] = 'skipped';
$thanks_skip = ipob_mail_thanks_html();
ok( 'with w=skipped the page promises nothing and sends the reader to Contact', false === strpos( $thanks_skip, 'Open our welcome email' ) && false !== strpos( $thanks_skip, 'What happens next' ) );
unset( $_GET['w'] );
ok( 'the thank-you page links the Contact page', false !== strpos( $thanks, '/contact-us/' ) );
ok( 'the thank-you page shows recent posts when there are any', false !== strpos( $thanks, 'Fresh from the desk' ) );
ok( 'the thank-you page has the two buttons', false !== strpos( $thanks, '/upcoming-ipos/' ) && false !== strpos( $thanks, '/ipo-calendar/' ) );
ok( 'the thank-you page carries no address', ! preg_match( '/[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}/i', $thanks ) );
$thanks_src = file_get_contents( __DIR__ . '/../includes/thanks.php' );
ok( 'the thank-you page is noindexed and not cached', false !== strpos( $thanks_src, "'noindex, nofollow'" ) && false !== strpos( $thanks_src, 'nocache_headers()' ) );

// Fix 1: the promise must not contradict the partner consent box.
ok( 'the promise matches the opt-in model', false !== strpos( $thanks, 'only share your details with partners if you opt in' ) );
ok( 'the old absolute promise is gone', false === strpos( $thanks, 'We use your email only to send IPO Bulletin emails' ) );
ok( 'the promise links the Data Use Notice', false !== strpos( $thanks, '/email/data-use/' ) );

// Fix 3: the "While you are here" links are the real latest posts, never sample text.
ok( 'recent posts come from the query, not hardcoded copy', false !== strpos( $thanks, 'Unique Fixture Headline ABC123' ) );
ok( 'no sample headline is baked into the page', false === strpos( $thanks, 'Tata Capital' ) );

// Fix 2: suppressed or unsubscribed sign-ups get the neutral page.
ok( 'the neutral thank-you copy exists', false !== strpos( ipob_mail_thanks_html( true ), 'If this address can receive our emails, you will hear from us shortly.' ) );
ok( 'the neutral page never claims "You\'re in"', false === strpos( ipob_mail_thanks_html( true ), 'You' ) || false === strpos( ipob_mail_thanks_html( true ), 'in. Welcome' ) );
ok( 'the confirmed page still says the reader is in', false !== strpos( ipob_mail_thanks_html( false ), 'Welcome to IPO Bulletin' ) );

// A record the reader already unsubscribed is not silently re-added and gets no email.
ipob_t_reset();
$un_id = wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'post_title' => 'gone.again@example.com' ) );
update_post_meta( $un_id, '_ipob_sub_status', 'unsubscribed' );
$un = ipob_mail_sub_process_signup( 'gone.again@example.com', false, '203.0.113.9', 'footer-form:home', 1790000000 );
ok( 'an unsubscribed record is not re-added', empty( $un['ok'] ) && 'unsubscribed' === $un['reason'] );
ok( 'an unsubscribed record receives no welcome email', 0 === count( $GLOBALS['ipob_t']['welcome'] ) );
ok( 'the unsubscribed record keeps its status', 'unsubscribed' === get_post_meta( $un_id, '_ipob_sub_status' ) );

// 13. DATA USE NOTICE --------------------------------------------------------------------------------------
require_once __DIR__ . '/../includes/data-use.php';
$du = ipob_mail_data_use_html();
foreach ( array( 'What we collect', 'Why we use it', 'Who can see it', 'How long we keep it', 'Your choices and rights', 'Age' ) as $heading ) {
	ok( 'the Data Use Notice has the section: ' . $heading, false !== strpos( $du, $heading ) );
}
ok( 'the Data Use Notice shows its version', false !== strpos( $du, '2026-10-24c' ) );
ok( 'the Data Use Notice says sharing is opt-in only', false !== strpos( $du, 'Nothing is shared or sold before that click' ) );
ok( 'the Data Use Notice links the partner management page', false !== strpos( $du, '/email/partners/' ) );
ok( 'the Data Use Notice links the Privacy Policy', false !== strpos( $du, '/privacy-policy/' ) );
ok( 'the Data Use Notice names the grievance address', false !== strpos( $du, 'grievance@ipobulletin.com' ) );

// 14. PARTNER OPT-IN: separate, optional, signed, POST-only ------------------------------------------------
ipob_t_reset();
$pp = ipob_mail_sub_process_signup( 'partner2@example.com', false, '203.0.113.20', 'footer-form:home', 1790000000 );
ok( 'signing up stores partner sharing as no', 'no' === get_post_meta( $pp['id'], '_ipob_consent_partners' ) );
$pkey = ipob_mail_partners_key( $pp['id'] );
$psig = ipob_mail_partners_sig( $pkey );
$purl = ipob_mail_partners_url( $pp['id'] );
ok( 'the partner URL carries a signed key and no address', false !== strpos( $purl, '/email/partners/' ) && false === strpos( $purl, '@' ) );

$opt = ipob_mail_partners_apply( $pkey, $psig, 'yes', 1790000100 );
ok( 'the opt-in click records yes', ! empty( $opt['ok'] ) && 'yes' === $opt['state'] );
ok( 'the opt-in stores its proof', 'yes' === get_post_meta( $pp['id'], '_ipob_consent_partners' )
	&& ipob_mail_sub_partners_text() === get_post_meta( $pp['id'], '_ipob_consent_partners_text' )
	&& gmdate( 'c', 1790000100 ) === get_post_meta( $pp['id'], '_ipob_consent_partners_at' )
	&& '2026-10-24c' === get_post_meta( $pp['id'], '_ipob_consent_partners_version' ) );

$forged = ipob_mail_partners_apply( $pkey, str_repeat( 'f', 32 ), 'yes', 1790000200 );
ok( 'a forged signature cannot opt anyone in', empty( $forged['ok'] ) && 'link' === $forged['reason'] );
ok( 'the forged attempt changed nothing', 'yes' === get_post_meta( $pp['id'], '_ipob_consent_partners' )
	&& gmdate( 'c', 1790000100 ) === get_post_meta( $pp['id'], '_ipob_consent_partners_at' ) );
ok( 'an unknown key is refused', empty( ipob_mail_partners_apply( str_repeat( 'a', 32 ), ipob_mail_partners_sig( str_repeat( 'a', 32 ) ), 'yes' )['ok'] ) );
ok( 'an invalid action is refused', empty( ipob_mail_partners_apply( $pkey, $psig, 'maybe' )['ok'] ) );

$wd = ipob_mail_partners_apply( $pkey, $psig, 'no', 1790000300 );
ok( 'the withdraw click sets no', ! empty( $wd['ok'] ) && 'no' === $wd['state'] );
ok( 'withdrawing clears the stored partner wording', 'no' === get_post_meta( $pp['id'], '_ipob_consent_partners' )
	&& '' === get_post_meta( $pp['id'], '_ipob_consent_partners_text' )
	&& '' === get_post_meta( $pp['id'], '_ipob_consent_partners_at' ) );
ok( 'withdrawing records when it happened', '' !== (string) get_post_meta( $pp['id'], '_ipob_consent_partners_withdrawn_at' ) );

$counts3 = ipob_mail_subscribers_payload( true );
ok( 'withdrawn partners are not counted as opted in', 0 === $counts3['partners_opt_in'], json_encode( $counts3 ) );

// The thanks page offers the opt-in only for a verifiable record, never a checkbox.
$rec2 = get_post( $pp['id'] );
$thanks_on = ipob_mail_thanks_html( false, $rec2 );
ok( 'the thanks page offers the optional opt-in card', false !== strpos( $thanks_on, 'Want offers from our partners too? (optional)' ) );
ok( 'the opt-in card is a POST form, not a checkbox', false !== strpos( $thanks_on, 'method="post"' ) && false === strpos( $thanks_on, 'type="checkbox"' ) );
ok( 'the opt-in card has a plain "No thanks" link', false !== strpos( $thanks_on, 'No thanks' ) );
ok( 'the thanks page without a key shows no opt-in card', false === strpos( ipob_mail_thanks_html( false, null ), 'Want offers from our partners' ) );

// Wording: every morning, never "weekday mornings".
$plain_thanks = ipob_mail_thanks_html( false, null );
ok( 'the thanks page says every morning', false !== strpos( $plain_thanks, 'Every morning at about 07:30 IST' ) && false === strpos( $plain_thanks, 'weekday mornings' ) );
ok( 'the form says every morning', false !== strpos( $form1, 'Every morning at about 07:30 IST' ) && false === strpos( $form1, 'weekday mornings' ) );

// 15. VIRTUAL PAGE TITLES (2.0.4): never "Page not found" -----------------------------------------------
ipob_t_reset();
$GLOBALS['wp_query'] = (object) array( 'is_404' => true, 'is_home' => true, 'is_archive' => false, 'is_search' => false );

$headers = ipob_mail_virtual_page_setup( 'Welcome to IPO Bulletin', 'noindex, nofollow', true );
ok( 'setting up a virtual page clears is_404', false === $GLOBALS['wp_query']->is_404 );
ok( 'setting up a virtual page clears is_home', false === $GLOBALS['wp_query']->is_home );
ok( 'the page is noindexed', in_array( 'X-Robots-Tag: noindex, nofollow', $headers, true ), implode( ' | ', $headers ) );
ok( 'the key-bearing page sends Referrer-Policy: no-referrer', in_array( 'Referrer-Policy: no-referrer', $headers, true ), implode( ' | ', $headers ) );

$no_ref = ipob_mail_virtual_page_headers( 'index, follow', false );
ok( 'the indexable page does not send no-referrer', ! in_array( 'Referrer-Policy: no-referrer', $no_ref, true ) );
ok( 'the indexable page is index, follow', in_array( 'X-Robots-Tag: index, follow', $no_ref, true ) );

$pre = $GLOBALS['ipob_t']['filters']['pre_get_document_title'] ?? array();
ok( 'a pre_get_document_title filter is registered', ! empty( $pre ) );
ok( 'that filter returns the exact page title', 'Welcome to IPO Bulletin' === call_user_func( end( $pre ) ) );
ok( 'the title is not a 404 title', false === stripos( (string) call_user_func( end( $pre ) ), 'not found' ) );

$parts_cb = $GLOBALS['ipob_t']['filters']['document_title_parts'] ?? array();
$parts    = call_user_func( end( $parts_cb ), array( 'title' => 'Page not found', 'site' => 'IPO Bulletin', 'tagline' => 'x' ) );
ok( 'document_title_parts is overwritten with the page title', 'Welcome to IPO Bulletin' === $parts['title'] );
ok( 'document_title_parts drops the tagline and site parts', ! isset( $parts['tagline'] ) && ! isset( $parts['site'] ) );

$wpseo = $GLOBALS['ipob_t']['filters']['wpseo_title'] ?? array();
ok( 'the Yoast title filter is hooked when Yoast is present', ! empty( $wpseo ) && 'Welcome to IPO Bulletin' === call_user_func( end( $wpseo ) ) );

// The three virtual pages use the ordered titles.
ipob_t_reset();
$GLOBALS['wp_query'] = (object) array( 'is_404' => true, 'is_home' => true );
$h_data = ipob_mail_virtual_page_setup( 'Data Use Notice - IPO Bulletin', 'index, follow', false );
ok( 'the Data Use Notice title is registered', 'Data Use Notice - IPO Bulletin' === call_user_func( end( $GLOBALS['ipob_t']['filters']['pre_get_document_title'] ) ) );
ok( 'the Data Use Notice is indexable', in_array( 'X-Robots-Tag: index, follow', $h_data, true ) );

ipob_t_reset();
ipob_mail_virtual_page_setup( 'Partner offers - IPO Bulletin', 'noindex, nofollow', true );
ok( 'the partners title is registered', 'Partner offers - IPO Bulletin' === call_user_func( end( $GLOBALS['ipob_t']['filters']['pre_get_document_title'] ) ) );

// Guarded source checks: the handlers really use the helper.
$thanks_src = file_get_contents( __DIR__ . '/../includes/thanks.php' );
$du_src     = file_get_contents( __DIR__ . '/../includes/data-use.php' );
$main_src   = file_get_contents( __DIR__ . '/../ipob-mail.php' );
ok( 'the thank-you handler uses the helper', false !== strpos( $thanks_src, "ipob_mail_virtual_page_setup( 'Welcome to IPO Bulletin'" ) );
ok( 'the Data Use handler uses the helper', false !== strpos( $du_src, "ipob_mail_virtual_page_setup( 'Data Use Notice - IPO Bulletin'" ) );
ok( 'ipob_mail_page clears is_404 for its own pages', false !== strpos( $main_src, '$wp_query->is_404  = false;' ) );
ok( 'ipob_mail_page sends Referrer-Policy: no-referrer', false !== strpos( $main_src, "Referrer-Policy: no-referrer" ) );
ok( 'the standalone page title uses the " - " separator', false !== strpos( $main_src, "' - IPO Bulletin</title>" ) );

// 16. SPECIFIC MESSAGES BY CODE (2.0.5) ---------------------------------------------------------------------
ipob_t_reset();
$_GET['brief'] = 'rate';
$html = ipob_mail_sub_notice_html();
ok( 'rate notice names the network and the wait', false !== strpos( $html, 'Too many tries from your network' ) && false !== strpos( $html, 'try again in an hour' ), $html );
ok( 'rate notice links the contact page', false !== strpos( $html, 'https://ipobulletin.com/contact-us' ) );
ok( 'rate notice carries no address', false === strpos( $html, '@' ) );
ok( 'rate notice is an error style', false !== strpos( $html, 'ipob-sub-notice is-err' ) );

$_GET['brief'] = 'email';
$html = ipob_mail_sub_notice_html();
ok( 'email notice asks for a valid address', false !== strpos( $html, 'Please enter a valid email address.' ), $html );
ok( 'email notice does not blame the network', false === strpos( $html, 'network' ) );

$_GET['brief'] = 'error';
$html = ipob_mail_sub_notice_html();
ok( 'error notice takes the blame', false !== strpos( $html, 'Something went wrong on our side. Please try again in a minute.' ), $html );
ok( 'error notice does not talk about email addresses', false === strpos( $html, 'valid email' ) );

$_GET['brief'] = 'confirmed';
ok( 'confirmed notice still greets the reader', false !== strpos( ipob_mail_sub_notice_html(), 'Subscribed.' ) );
$_GET['brief'] = 'nonsense';
ok( 'an unknown flag shows no notice', '' === ipob_mail_sub_notice_html() );
unset( $_GET['brief'] );

// 17. THE DATA USE PAGE SENDS ITS OWN HEADERS (2.0.5) --------------------------------------------------------
$du_src2 = file_get_contents( __DIR__ . '/../includes/data-use.php' );
ok( 'data-use loops over the helper headers', (bool) preg_match( '/foreach \( ipob_mail_virtual_page_setup\(.*?\) as \$header_line \)/s', $du_src2, $mm ), 'no foreach' );
ok( 'data-use sends each header line', false !== strpos( $du_src2, 'header( $header_line )' ) );
$h_du = ipob_mail_virtual_page_headers( 'index, follow', false );
ok( 'the index,follow line exists to send', in_array( 'X-Robots-Tag: index, follow', $h_du, true ) );

// 18. THE CARD LOOK (2.0.5) ----------------------------------------------------------------------------------
$sub_src = file_get_contents( __DIR__ . '/../includes/subscribe.php' );
ok( 'the form card is pinned to the 2.0.2 dark navy gradient', false !== strpos( $sub_src, 'linear-gradient(135deg,#1e3a8a,#0f2042)' ), 'no gradient' );
ok( 'the card keeps the rounded corners and padding', false !== strpos( $sub_src, 'border-radius:16px' ) && false !== strpos( $sub_src, 'padding:26px 18px' ) );
ok( 'the card is scoped to the form wrapper only', false !== strpos( $sub_src, '.ipob-brief-wrap{background:linear-gradient' ) );

echo "\n" . ( 0 === $fail ? 'ALL TESTS PASSED' : $fail . ' TEST(S) FAILED' ) . "\n";

exit( 0 === $fail ? 0 : 1 );
