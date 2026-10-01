<?php
/**
 * Test-only stand-in for the live theme's subscriber endpoints (the theme is not in this repo):
 * GET /ipob/v1/subscribers and POST /ipob/v1/notify-subscribers (sends "[IPO Bulletin Alert] …" via wp_mail).
 * Also makes wp_mail "succeed" without a mail server, so a blocked alert (false) is distinguishable.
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
add_filter( 'pre_wp_mail', function ( $return ) { return null === $return ? true : $return; }, 100 );
