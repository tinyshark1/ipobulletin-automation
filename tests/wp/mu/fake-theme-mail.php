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
		'callback' => function () {
			$rows = array( array( 'email' => 'reader.one@example.com' ), array( 'email' => 'Reader.Two@example.com' ) );
			foreach ( get_posts( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'numberposts' => -1 ) ) as $p ) {
				$rows[] = array( 'email' => $p->post_title );   // like the live theme: published records only
			}
			return array( 'subscribers' => $rows );
		} ) );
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
// Like the live theme: a new address gets a published "ipob_subscriber" record; an existing record (even a draft or
// trashed one) is left as it is, and the page still says "You're subscribed".
add_action( 'init', function () {
	register_post_type( 'ipob_subscriber', array( 'public' => false, 'show_ui' => true, 'supports' => array( 'title' ) ) );
} );
function ipob_test_subscriber_record( $email ) {
	$found = get_posts( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'any,trash', 'title' => $email, 'numberposts' => 1 ) );
	return $found ? $found[0] : null;
}
add_action( 'admin_post_nopriv_ipob_theme_subscribe', function () {
	$email = sanitize_email( wp_unslash( $_POST['subscriber_email'] ?? '' ) ); // phpcs:ignore
	if ( $email && ! ipob_test_subscriber_record( $email ) ) {
		update_post_meta( wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'post_title' => $email ) ), 'subscriber_email', $email );
	}
	wp_safe_redirect( home_url( '/?subscribed=1' ) );
	exit;
} );
// Test-only: create a subscriber record in a given state, and read its state back.
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-test/v1', '/subscriber-record', array(
		array( 'methods' => 'POST', 'permission_callback' => '__return_true', 'callback' => function ( $r ) {
			$id = wp_insert_post( array( 'post_type' => 'ipob_subscriber', 'post_status' => 'publish', 'post_title' => (string) $r['email'] ) );
			foreach ( (array) ( $r['meta'] ?? array() ) as $k => $v ) { update_post_meta( $id, $k, $v ); }
			if ( 'trash' === $r['status'] ) { wp_trash_post( $id ); } elseif ( $r['status'] ) { wp_update_post( array( 'ID' => $id, 'post_status' => (string) $r['status'] ) ); }
			return array( 'id' => $id );
		} ),
		array( 'methods' => 'GET', 'permission_callback' => '__return_true', 'callback' => function ( $r ) {
			$p = ipob_test_subscriber_record( (string) $r['email'] );
			return $p ? array( 'id' => $p->ID, 'status' => $p->post_status, 'meta' => array_keys( get_post_meta( $p->ID ) ) ) : array( 'id' => 0 );
		} ),
	) );
	register_rest_route( 'ipob-test/v1', '/subscriber-delete', array( 'methods' => 'POST', 'permission_callback' => '__return_true',
		'callback' => function ( $r ) { $p = ipob_test_subscriber_record( (string) $r['email'] ); return array( 'deleted' => $p ? (bool) wp_delete_post( $p->ID, true ) : false ); } ) );
} );
add_action( 'admin_post_nopriv_ipob_theme_subscribe_raw', function () {
	header( 'Location: ' . home_url( '/?subscribed=1' ), true, 302 );
	exit;
} );
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-test/v1', '/versions', array( 'methods' => 'GET', 'permission_callback' => '__return_true',
		'callback' => function () { return array( 'mail' => get_option( 'ipob_mail_version' ), 'hubs' => get_option( 'ipob_hubs_version' ) ); } ) );
} );
