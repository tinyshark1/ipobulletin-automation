<?php
/**
 * Test-only stand-in for the live theme's subscriber endpoints (the theme is not in this repo):
 * GET /ipob/v1/subscribers and POST /ipob/v1/notify-subscribers (sends "[IPO Bulletin Alert] …" via wp_mail).
 * Also makes wp_mail "succeed" without a mail server, so a blocked alert (false) is distinguishable, and keeps the
 * last delivered email for the tests (GET /ipob-test/v1/last-mail).
 */
add_action( 'rest_api_init', function () {
	$admin = function () { return current_user_can( 'edit_posts' ); };
	register_rest_route( 'ipob/v1', '/subscribers', array( 'methods' => 'GET', 'permission_callback' => $admin,
		'callback' => function () { return array( 'subscribers' => array( array( 'email' => 'reader.one@example.com' ), array( 'email' => 'Reader.Two@example.com' ) ) ); } ) );
	register_rest_route( 'ipob/v1', '/notify-subscribers', array( 'methods' => 'POST', 'permission_callback' => $admin,
		'callback' => function () { return array( 'message' => 'theme broadcast sent', 'sent' => 2 ); } ) );
	register_rest_route( 'ipob-test/v1', '/mail-probe', array( 'methods' => 'GET', 'permission_callback' => '__return_true',
		'callback' => function ( $r ) { return array( 'sent' => wp_mail( 'reader.one@example.com', (string) $r['subject'], 'body' ) ); } ) );
} );
add_filter( 'pre_wp_mail', function ( $return, $atts ) {
	if ( null === $return ) {                                   // delivered: keep the last one for the follow checks
		$n = (int) get_option( 'ipob_test_mail_count', 0 ) + 1;
		update_option( 'ipob_test_mail_count', $n, false );
		update_option( 'ipob_test_last_mail', array( 'n' => $n, 'to' => $atts['to'], 'subject' => $atts['subject'], 'message' => $atts['message'], 'headers' => $atts['headers'] ), false );
	}
	return null === $return ? true : $return;
}, 100, 2 );
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-test/v1', '/last-mail', array( 'methods' => 'GET', 'permission_callback' => '__return_true',
		'callback' => function () { return get_option( 'ipob_test_last_mail', array( 'n' => 0 ) ); } ) );
} );
// Test-only: move win-back "sent" times back, so the 14-day pause rule can be checked without waiting.
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-test/v1', '/winback-backdate', array( 'methods' => 'POST', 'permission_callback' => '__return_true',
		'callback' => function ( $r ) {
			$w = get_option( 'ipob_mail_winback', array() );
			foreach ( (array) ( $w['sent'] ?? array() ) as $h => $t ) { $w['sent'][ $h ] = $t - (int) $r['days'] * DAY_IN_SECONDS; }
			update_option( 'ipob_mail_winback', $w, false );
			return array( 'ok' => true );
		} ) );
} );
// Test-only stand-in for the theme's homepage "Get daily updates" form: admin-post.php?action=ipob_theme_subscribe
// redirects to /?subscribed=1 with wp_safe_redirect; ipob_theme_subscribe_raw does it with a raw header().
add_action( 'admin_post_nopriv_ipob_theme_subscribe', function () {
	wp_safe_redirect( home_url( '/?subscribed=1' ) );
	exit;
} );
add_action( 'admin_post_nopriv_ipob_theme_subscribe_raw', function () {
	header( 'Location: ' . home_url( '/?subscribed=1' ), true, 302 );
	exit;
} );
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-test/v1', '/versions', array( 'methods' => 'GET', 'permission_callback' => '__return_true',
		'callback' => function () { return array( 'mail' => get_option( 'ipob_mail_version' ), 'hubs' => get_option( 'ipob_hubs_version' ) ); } ) );
} );
