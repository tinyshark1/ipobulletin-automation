<?php
/**
 * test-secret.php - the signing secret must survive a plugin replace (2.0.5).
 *
 * If ipob_mail_secret() regenerated the option on update, every cached sign-up form (whose token is
 * HMAC(secret, day)) and every emailed unsubscribe link (HMAC(secret, "ipob-mail:"+email)) would fail
 * at once. This runs the real includes/secret.php in TWO separate PHP processes against one shared
 * option store - which is exactly what a plugin "Replace current with uploaded" looks like.
 *
 *   php wp-plugin/ipob-mail/tests/test-secret.php
 */
error_reporting( E_ALL & ~E_DEPRECATED & ~E_NOTICE );

$ipob_state = getenv( 'IPOB_TEST_STATE' );
if ( ! $ipob_state ) {
	$ipob_state = sys_get_temp_dir() . '/ipob_secret_' . getmypid() . '.json';
	putenv( 'IPOB_TEST_STATE=' . $ipob_state );
	@unlink( $ipob_state );
}

define( 'ABSPATH', __DIR__ . '/' );

function ipob_state_read() {
	global $ipob_state;
	if ( ! file_exists( $ipob_state ) ) {
		return array();
	}
	$data = json_decode( (string) file_get_contents( $ipob_state ), true );
	return is_array( $data ) ? $data : array();
}
function ipob_state_write( $data ) {
	global $ipob_state;
	file_put_contents( $ipob_state, json_encode( $data ) );
}
function get_option( $name, $default = false ) {
	$s = ipob_state_read();
	return array_key_exists( $name, $s ) ? $s[ $name ] : $default;
}
function add_option( $name, $value = '', $deprecated = '', $autoload = 'yes' ) {
	$s = ipob_state_read();
	if ( array_key_exists( $name, $s ) ) {
		return false;
	}
	$s[ $name ] = $value;
	ipob_state_write( $s );
	return true;
}
function update_option( $name, $value, $autoload = null ) {
	$s          = ipob_state_read();
	$s[ $name ] = $value;
	ipob_state_write( $s );
	return true;
}

require_once __DIR__ . '/../includes/secret.php';

/* ------------------------------------------------------------------- child mode: one plugin load */
if ( in_array( '--emit', $argv, true ) ) {
	echo ipob_mail_secret();
	exit( 0 );
}
if ( in_array( '--emit-source', $argv, true ) ) {
	echo ipob_mail_secret_source();
	exit( 0 );
}

/* ------------------------------------------------------------------- parent: two fresh processes */
$fail = 0;
$n    = 0;
function ok( $label, $cond, $extra = '' ) {
	global $fail, $n;
	$n++;
	if ( $cond ) {
		echo "PASS  {$label}\n";
	} else {
		$fail++;
		echo "FAIL  {$label}" . ( '' === $extra ? '' : "  ({$extra})" ) . "\n";
	}
}

$php   = PHP_BINARY;
$self  = escapeshellarg( __FILE__ );
$cmd1  = escapeshellarg( $php ) . ' ' . $self . ' --emit';
$first = trim( (string) shell_exec( $cmd1 ) );
$second = trim( (string) shell_exec( $cmd1 ) );

ok( 'a fresh install creates a secret', 64 === strlen( $first ), 'len=' . strlen( $first ) );
ok( 'the secret is 64 hex characters', (bool) preg_match( '/^[0-9a-f]{64}$/', $first ) );
ok( 'a second page load reuses it', $first === $second );

$state = ipob_state_read();
ok( 'it lives in the ipob_mail_secret option', isset( $state['ipob_mail_secret'] ) );
ok( 'the stored option equals what the plugin returns', ( $state['ipob_mail_secret'] ?? '' ) === $first );

// A plugin replace: the option exists, the PHP process is brand new. Nothing may regenerate.
$third = trim( (string) shell_exec( $cmd1 ) );
ok( 'a plugin replace keeps the same secret', $first === $third );

$source = trim( (string) shell_exec( escapeshellarg( $php ) . ' ' . $self . ' --emit-source' ) );
ok( 'the option is the source (no constant defined)', 'option' === $source );

// The tokens built from it must match across "versions".
function tok( $secret, $email ) {
	return substr( hash_hmac( 'sha256', 'ipob-mail:' . strtolower( trim( $email ) ), $secret ), 0, 32 );
}
ok( 'an unsubscribe token still verifies after the replace', tok( $first, 'reader@example.com' ) === tok( $third, 'reader@example.com' ) );
ok( 'the form token derived from the secret still matches', hash_hmac( 'sha256', 'ipob-sub-form:2026-10-24', $first ) === hash_hmac( 'sha256', 'ipob-sub-form:2026-10-24', $third ) );

@unlink( $ipob_state );

echo "\n" . ( 0 === $fail ? 'ALL TESTS PASSED' : $fail . ' TEST(S) FAILED' ) . "  ({$n} assertions)\n";
exit( $fail ? 1 : 0 );
