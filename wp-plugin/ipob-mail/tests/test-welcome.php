<?php
/**
 * Unit tests for the Day-0 welcome email (ipob-mail 2.0.1).
 *
 * Renders templates/welcome-day0.json through the real ipob_mail_welcome_day0() with a small
 * stub set: no WordPress, no database, no email is sent.
 *
 *     php wp-plugin/ipob-mail/tests/test-welcome.php
 */

error_reporting( E_ALL );

define( 'ABSPATH', __DIR__ . '/' );
define( 'MINUTE_IN_SECONDS', 60 );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'DAY_IN_SECONDS', 86400 );

$GLOBALS['w'] = array( 'posts' => array(), 'options' => array(), 'transients' => array(), 'meta' => array(), 'mail_calls' => 0 );

// ---------------------------------------------------------------- stubs ----

function add_action( ...$a ) {}
function remove_action( ...$a ) {}
function add_filter( ...$a ) {}
function register_rest_route( ...$a ) {}
function add_shortcode( ...$a ) {}
function do_action( ...$a ) {}
function apply_filters( $h, $v ) {
	if ( 'ipob_mail_welcome_template_path' === $h && isset( $GLOBALS['w']['tpl_path'] ) ) {
		return $GLOBALS['w']['tpl_path'];
	}
	return $v;
}
function get_option( $k, $d = false ) { return $GLOBALS['w']['options'][ $k ] ?? $d; }
function update_option( $k, $v, $a = null ) { $GLOBALS['w']['options'][ $k ] = $v; return true; }
function get_transient( $k ) { return $GLOBALS['w']['transients'][ $k ] ?? false; }
function set_transient( $k, $v, $t = 0 ) { $GLOBALS['w']['transients'][ $k ] = $v; return true; }
function home_url( $p = '/' ) { return 'https://ipobulletin.com' . $p; }
function esc_attr( $v ) { return htmlspecialchars( (string) $v, ENT_QUOTES, 'UTF-8' ); }
function esc_html( $v ) { return htmlspecialchars( (string) $v, ENT_QUOTES, 'UTF-8' ); }
function esc_url( $v ) { return (string) $v; }
function is_email( $v ) { return (bool) preg_match( '/^[^@\s]+@[^@\s.]+\.[a-z]{2,}$/i', (string) $v ); }
function get_posts( $args = array() ) { return $GLOBALS['w']['posts']; }
function get_permalink( $id = 0 ) { return 'https://ipobulletin.com/p/' . (int) $id . '/'; }
function get_the_title( $id = 0 ) { return $GLOBALS['w']['title'] ?? 'Title ' . (int) $id; }
function nocache_headers() {}
function status_header( $c ) {}
function wp_mail( ...$a ) {
	$GLOBALS['w']['mail_calls'] = ( $GLOBALS['w']['mail_calls'] ?? 0 ) + 1;
	return (bool) ( $GLOBALS['w']['wp_mail_ok'] ?? true );
}
function is_wp_error( $v ) { return $v instanceof WP_Error_Stub; }
class WP_Error_Stub { public $m; public function __construct( $m ) { $this->m = $m; } public function get_error_message() { return $this->m; } }
function get_post_meta( $id, $key = '', $single = false ) { return $GLOBALS['w']['meta'][ $id ][ $key ] ?? ''; }
function update_post_meta( $id, $key, $value ) { $GLOBALS['w']['meta'][ $id ][ $key ] = $value; return true; }
function delete_post_meta( $id, $key ) { unset( $GLOBALS['w']['meta'][ $id ][ $key ] ); return true; }

// helpers the plugin provides elsewhere
function ipob_mail_normalise( $e ) { return strtolower( trim( (string) $e ) ); }
function ipob_mail_hash( $e ) { return hash( 'sha256', ipob_mail_normalise( $e ) ); }
function ipob_mail_secret() { return 'unit-secret'; }
function ipob_mail_token( $e ) { return substr( hash_hmac( 'sha256', 'ipob-mail:' . ipob_mail_normalise( $e ), ipob_mail_secret() ), 0, 32 ); }
function ipob_mail_ref_code( $e ) { return substr( ipob_mail_hash( $e ), 0, 10 ); }
function ipob_mail_is_suppressed( $e ) { return (bool) ( $GLOBALS['w']['suppressed'] ?? false ); }
function ipob_mail_bounced_hashes() { return array(); }
function ipob_mail_paused_hashes() { return array(); }
function ipob_mail_welcome_state() { return $GLOBALS['w']['welcome'] ?? array( 'rows' => array() ); }
function ipob_mail_sub_find( $email ) {
	return isset( $GLOBALS['w']['record'] ) && $email === $GLOBALS['w']['record']->email ? $GLOBALS['w']['record'] : null;
}
function ipob_mail_sub_partners_text() { return 'We may share your email with partners we trust.'; }
function ipob_mail_partners_opted_in( $r ) { return false; }
function ipob_mail_partners_sig( $k ) { return 'sig'; }
function sanitize_key( $v ) { return strtolower( preg_replace( '/[^a-z0-9_\-]/i', '', (string) $v ) ); }
function wp_unslash( $v ) { return $v; }
function get_header() {}
function get_footer() {}
function ipob_mail_count_key( $a, $b = '' ) {}
function ipob_mail_reactivate_on_signup( $e, $b ) { return array(); }
function ipob_mail_note_signup( $a ) {}
define( 'IPOB_MAIL_GRIEVANCE', 'grievance@ipobulletin.com' );
define( 'IPOB_MAIL_OPT_WELCOME', 'ipob_mail_welcome_state' );

require_once __DIR__ . '/../includes/follow.php';            // b64url(), preferences_url(), privacy_url()
require_once __DIR__ . '/../includes/instant-welcome.php';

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

$EMAIL = 'reader@example.com';

// ---- with a published post (the top-story block should render) -------------
$GLOBALS['w']['posts'] = array( (object) array( 'ID' => 4242 ) );
$GLOBALS['w']['title'] = 'Nifty closes above 25,000';

$mail = ipob_mail_welcome_day0( $EMAIL );
ok( 'the welcome email renders', is_array( $mail ) && 3 === count( $mail ) );

list( $subject, $html, $text ) = $mail;

ok( 'the subject is the ordered one', "You're in — welcome to IPO Bulletin" === $subject, $subject );
ok( 'the body welcomes the reader', false !== strpos( $html, 'Welcome aboard, and thank you.' ) );
ok( 'the body says what and when', false !== strpos( $html, 'Every morning at about 07:30 IST' ) );
ok( 'the email carries the signed partner link', false !== strpos( $html, '/email/partners/' ) );
ok( 'the email wording never says weekday mornings', false === strpos( $html, 'Weekday mornings' ) );
ok( 'the top-story button is present with a post', false !== strpos( $html, "Read today's top story" ) && false !== strpos( $html, 'https://ipobulletin.com/p/4242/' ) );
ok( 'the deliverability line is present', false !== strpos( $html, 'move it to Primary' ) );
ok( 'the trust line is present', false !== strpos( $html, 'is investment advice' ) );
ok( 'the trust line matches the consent boxes', false !== strpos( $html, 'only share your details with partners if you ticked the second box' ) );
ok( 'the old absolute promise is gone from the email', false === strpos( $html, 'We use your email only for IPO Bulletin emails' ) );
ok( 'the unsubscribe link is present', false !== strpos( $html, '/email/unsubscribe/' ) && false !== strpos( $html, ipob_mail_token( $EMAIL ) ) );
ok( 'the contact link is present', false !== strpos( $html, '/contact-us/' ) );
ok( 'the Data Use Notice link is present', false !== strpos( $html, '/email/data-use/' ) );
ok( 'the privacy link is present', false !== strpos( $html, '/privacy-policy/' ) );
ok( 'the grievance address is present', false !== strpos( $html, 'grievance@ipobulletin.com' ) );
ok( 'the reason line is present', false !== strpos( $html, 'You are receiving this because you subscribed at ipobulletin.com' ) );
ok( 'there is no tracking pixel and no remote image', false === strpos( $html, '<img' ) && false === strpos( $html, 'width="1"' ) );
ok( 'the reader address is not printed anywhere', false === strpos( $html, $EMAIL ) );
ok( 'the single-column wrapper is 600px max', false !== strpos( $html, 'max-width:600px' ) );
ok( 'a plain-text alternative exists', '' !== trim( $text ) && false !== strpos( $text, 'Unsubscribe in one click' ) );

// ---- without a published post (the block must disappear) -------------------
$GLOBALS['w']['posts'] = array();
$mail2 = ipob_mail_welcome_day0( $EMAIL );
ok( 'the top-story block is dropped when there is no post', false === strpos( $mail2[1], "Read today's top story" ) && false === strpos( $mail2[1], '<!--TOPSTORY-->' ) );
ok( 'the rest of the email still renders', false !== strpos( $mail2[1], 'Welcome aboard, and thank you.' ) );


// ==================================================================== 2.0.6: never fail silently -------------
require_once __DIR__ . '/../includes/thanks.php';

function w_reset( $opts = array() ) {
	$GLOBALS['w']['options']    = $opts;
	$GLOBALS['w']['transients'] = array();
	$GLOBALS['w']['meta']       = array();
	$GLOBALS['w']['welcome']    = array( 'rows' => array() );
	$GLOBALS['w']['mail_calls'] = 0;
	$GLOBALS['w']['wp_mail_ok'] = true;
	unset( $GLOBALS['w']['tpl_path'] );
	$GLOBALS['w']['record'] = (object) array( 'ID' => 77, 'email' => 'reader@example.com' );
}

$E = 'reader@example.com';

// Suspect 1a: the pipeline mirrored DIGEST_LIVE=false, so the instant welcome refuses to send.
w_reset( array( 'ipob_mail_live' => '0' ) );
ok( 'not live is recorded, not swallowed', 'skipped:not_live' === ipob_mail_welcome_record( $E, 'skipped:not live' ) );
$GLOBALS['w']['meta'] = array();
ok( 'not live: send returns false', false === ipob_mail_send_welcome_now( $E ) );
ok( 'not live: the record says skipped:not_live', 'skipped:not_live' === get_post_meta( 77, '_ipob_welcome_last_result' ) );
ok( 'not live: no email is attempted', 0 === $GLOBALS['w']['mail_calls'] );
ok( 'not live: the record carries a UTC time', (bool) preg_match( '/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00$/', (string) get_post_meta( 77, '_ipob_welcome_last_at' ) ), (string) get_post_meta( 77, '_ipob_welcome_last_at' ) );

// Suspect 1b: the welcome series seeded this hash as "already welcomed".
w_reset( array( 'ipob_mail_live' => '1' ) );
$GLOBALS['w']['welcome'] = array( 'rows' => array( hash( 'sha256', $E ) => array( 'first' => '2026-10-20', 'sent' => array( 0, 2, 5 ) ) ) );
ok( 'already welcomed: send returns false', false === ipob_mail_send_welcome_now( $E ) );
ok( 'already welcomed: the record says so', 'skipped:already_welcomed' === get_post_meta( 77, '_ipob_welcome_last_result' ) );
ok( 'already welcomed: no email is attempted', 0 === $GLOBALS['w']['mail_calls'] );

// Suspect 1c: the reader retried within 24 h, so the per-address transient blocks it.
w_reset( array( 'ipob_mail_live' => '1' ) );
set_transient( 'ipob_wel_' . substr( hash( 'sha256', $E ), 0, 32 ), 1, DAY_IN_SECONDS );
ok( 'rate limited: the record says so', false === ipob_mail_send_welcome_now( $E ) && 'skipped:rate_limited' === get_post_meta( 77, '_ipob_welcome_last_result' ) );

// Suspect 1d: a bounced, paused or unsubscribed address.
w_reset( array( 'ipob_mail_live' => '1' ) );
$GLOBALS['w']['suppressed'] = true;
ok( 'inactive: the record says so', false === ipob_mail_send_welcome_now( $E ) && 'skipped:inactive' === get_post_meta( 77, '_ipob_welcome_last_result' ) );

// Suspect 3: the bundled template cannot be read (or the %%PARTNERS_URL%% edit broke the JSON).
$GLOBALS['w']['suppressed'] = false;
w_reset( array( 'ipob_mail_live' => '1' ) );
$GLOBALS['w']['tpl_path'] = __DIR__ . '/does-not-exist.json';
ok( 'template missing: the record says so', false === ipob_mail_send_welcome_now( $E ) && 'template_missing' === get_post_meta( 77, '_ipob_welcome_last_result' ) );
unset( $GLOBALS['w']['tpl_path'] );

// Suspect 4: wp_mail() returns false (SMTP refused) - record the PHPMailer message and allow a retry.
w_reset( array( 'ipob_mail_live' => '1' ) );
$GLOBALS['w']['wp_mail_ok']           = false;
$GLOBALS['ipob_mail_mail_error']      = 'SMTP Error: The following recipients failed: reader@example.com';
ok( 'wp_mail false: send returns false', false === ipob_mail_send_welcome_now( $E ) );
ok( 'wp_mail false: the record says so', 'wp_mail_false' === get_post_meta( 77, '_ipob_welcome_last_result' ) );
ok( 'wp_mail false: the PHPMailer message is stored', false !== strpos( (string) get_post_meta( 77, '_ipob_welcome_last_detail' ), 'SMTP Error' ) );
ok( 'wp_mail false: no 24 h lockout is started', false === get_transient( 'ipob_wel_' . substr( hash( 'sha256', $E ), 0, 32 ) ) );
ok( 'wp_mail false: a retry is attempted at once', false === ipob_mail_send_welcome_now( $E ) && 2 === $GLOBALS['w']['mail_calls'] );

// Happy path: a real send records "sent" and starts the 24 h guard.
w_reset( array( 'ipob_mail_live' => '1' ) );
ok( 'sent: send returns true', true === ipob_mail_send_welcome_now( $E ) );
ok( 'sent: the record says sent', 'sent' === get_post_meta( 77, '_ipob_welcome_last_result' ) );
ok( 'sent: the 24 h guard starts', 1 === get_transient( 'ipob_wel_' . substr( hash( 'sha256', $E ), 0, 32 ) ) );
$w = get_option( 'ipob_mail_welcome_state', array() );
ok( 'sent: the welcome series state is updated', in_array( 0, (array) ( $w['rows'][ hash( 'sha256', $E ) ]['sent'] ?? array() ), true ) );

// The code is stored as a machine word, never with spaces or an address.
ok( 'codes are machine words', 'skipped:not_live' === ipob_mail_welcome_result_code( 'skipped:not live' ) );
ok( 'codes never contain an @', false === strpos( ipob_mail_welcome_result_code( 'skipped:already welcomed' ), '@' ) );

// ---- the thank-you page must not promise an email that was not sent ---------------------------------------
w_reset( array( 'ipob_mail_live' => '1' ) );
$_GET['w'] = 'sent';
$html_sent = ipob_mail_thanks_html();
ok( 'thanks page with w=sent asks the reader to open the welcome email', false !== strpos( $html_sent, 'Open our welcome email' ) );

$_GET['w'] = 'skipped';
$html_skip = ipob_mail_thanks_html();
ok( 'thanks page with w=skipped never says "open our welcome email"', false === strpos( $html_skip, 'Open our welcome email' ) );
ok( 'thanks page with w=skipped points at the Contact page', false !== strpos( $html_skip, 'What happens next' ) && false !== strpos( $html_skip, '/contact-us' ) );
ok( 'thanks page with w=skipped still confirms the subscription', false !== strpos( $html_skip, 'You&rsquo;re in!' ) );

unset( $_GET['w'] );
$html_none = ipob_mail_thanks_html();
ok( 'thanks page without w is neutral too', false === strpos( $html_none, 'Open our welcome email' ) && false !== strpos( $html_none, 'What happens next' ) );

// ---- the admin column is read-only and shows the result ----------------------------------------------------
$src = file_get_contents( __DIR__ . '/../includes/instant-welcome.php' );
ok( 'an admin Welcome column is registered', false !== strpos( $src, "_posts_columns" ) && false !== strpos( $src, "'ipob_welcome'" ) );
ok( 'the column renders the stored result and time', false !== strpos( $src, 'IPOB_MAIL_META_WELCOME_RESULT' ) && false !== strpos( $src, 'IPOB_MAIL_META_WELCOME_AT' ) );
ok( 'the column adds no form and no action', false === strpos( $src, 'ipob_welcome_resend' ) );

echo "\n" . ( 0 === $fail ? 'ALL TESTS PASSED' : $fail . ' TEST(S) FAILED' ) . "\n";
exit( 0 === $fail ? 0 : 1 );
