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

$GLOBALS['w'] = array( 'posts' => array(), 'options' => array(), 'transients' => array() );

// ---------------------------------------------------------------- stubs ----

function add_action( ...$a ) {}
function add_filter( ...$a ) {}
function register_rest_route( ...$a ) {}
function add_shortcode( ...$a ) {}
function do_action( ...$a ) {}
function apply_filters( $h, $v ) { return $v; }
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
function wp_mail( ...$a ) { return true; }

// helpers the plugin provides elsewhere
function ipob_mail_normalise( $e ) { return strtolower( trim( (string) $e ) ); }
function ipob_mail_hash( $e ) { return hash( 'sha256', ipob_mail_normalise( $e ) ); }
function ipob_mail_secret() { return 'unit-secret'; }
function ipob_mail_token( $e ) { return substr( hash_hmac( 'sha256', 'ipob-mail:' . ipob_mail_normalise( $e ), ipob_mail_secret() ), 0, 32 ); }
function ipob_mail_ref_code( $e ) { return substr( ipob_mail_hash( $e ), 0, 10 ); }
function ipob_mail_is_suppressed( $e ) { return false; }
function ipob_mail_bounced_hashes() { return array(); }
function ipob_mail_paused_hashes() { return array(); }
function ipob_mail_welcome_state() { return array( 'rows' => array() ); }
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

echo "\n" . ( 0 === $fail ? 'ALL TESTS PASSED' : $fail . ' TEST(S) FAILED' ) . "\n";
exit( 0 === $fail ? 0 : 1 );
