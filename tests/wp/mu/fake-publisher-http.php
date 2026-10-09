<?php
/**
 * Test-only (tests/wp): stands in for Gemini and the GitHub API for ipob-publisher's observer, and captures mail.
 * Options steer it: ipob_test_gemini_status (200 default), ipob_test_github_status (204), ipob_test_old_workflow
 * (1 = answer 422 when 1.4.0 inputs are sent). Requests seen are stored in ipob_test_requests.
 * POST /wp-json/ipob-test/v1/set {key, value} and POST /ipob-test/v1/observe {at} drive it from check_publisher.py.
 */
defined( 'ABSPATH' ) || exit;
define( 'IPOB_PUBLISHER_NO_SLEEP', true );

function ipob_test_log( $what ) {
	$log   = get_option( 'ipob_test_requests', array() );
	$log[] = $what;
	update_option( 'ipob_test_requests', $log, 'no' );
}

add_filter( 'pre_http_request', function ( $pre, $args, $url ) {
	if ( false !== strpos( $url, 'generativelanguage.googleapis.com' ) ) {
		ipob_test_log( array( 'to' => 'gemini', 'url' => preg_replace( '/\?.*/', '', $url ) ) );
		$code = (int) get_option( 'ipob_test_gemini_status', 200 );
		if ( 200 !== $code ) {
			return array( 'response' => array( 'code' => $code, 'message' => 'x' ), 'body' => '{}', 'headers' => array(), 'cookies' => array() );
		}
		$para = '<p>An application supported by blocked amount lets your bank hold the money for an IPO bid until the '
			. 'allotment is decided, so the funds never leave your account unless shares are allotted to you. Investors '
			. 'should read the rules set by the regulator and the exchanges before applying and keep enough balance in '
			. 'the linked account for the full bid value at the upper end of the price band.</p>';
		$html = '<h2>How it works</h2>' . str_repeat( $para, 9 ) . '<h2>FAQ</h2><p>Is it safe? Yes, it is a regulated process.</p>';
		$art  = wp_json_encode( array( 'excerpt' => 'How the blocked-amount process works.', 'content_html' => $html ) );
		$body = wp_json_encode( array( 'candidates' => array( array( 'content' => array( 'parts' => array( array( 'text' => $art ) ) ) ) ) ) );
		return array( 'response' => array( 'code' => 200, 'message' => 'OK' ), 'body' => $body, 'headers' => array(), 'cookies' => array() );
	}
	if ( false !== strpos( $url, 'api.github.com' ) ) {
		$sent = json_decode( (string) $args['body'], true );
		ipob_test_log( array( 'to' => 'github', 'inputs' => $sent['inputs'] ?? array() ) );
		$code = (int) get_option( 'ipob_test_github_status', 204 );
		if ( get_option( 'ipob_test_old_workflow' ) && isset( $sent['inputs']['source'] ) ) {
			$code = 422;
		}
		return array( 'response' => array( 'code' => $code, 'message' => 'x' ), 'body' => '', 'headers' => array(), 'cookies' => array() );
	}
	return $pre;
}, 10, 3 );

add_filter( 'pre_wp_mail', function ( $null, $atts ) {
	if ( 0 !== strpos( (string) $atts['subject'], 'IPO Bulletin: a publishing slot' ) ) {
		return $null;                                  // other plugins' mail goes through their own test fakes
	}
	ipob_test_log( array( 'to' => 'mail', 'subject' => $atts['subject'], 'message' => $atts['message'] ) );
	return true;
}, 10, 2 );

add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob-test/v1', '/set', array(
		'methods' => 'POST', 'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback' => function ( WP_REST_Request $r ) {
			$k = sanitize_key( $r['key'] );
			null === $r['value'] ? delete_option( $k ) : update_option( $k, $r['value'], 'no' );
			return array( 'ok' => true );
		},
	) );
	register_rest_route( 'ipob-test/v1', '/log', array(
		'methods' => 'GET', 'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback' => function () {
			return array_values( (array) get_option( 'ipob_test_requests', array() ) );
		},
	) );
	register_rest_route( 'ipob-test/v1', '/observe', array(
		'methods' => 'POST', 'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback' => function ( WP_REST_Request $r ) {
			return ipob_publisher_observe( false, new DateTime( (string) $r['at'], new DateTimeZone( 'Asia/Kolkata' ) ) );
		},
	) );
} );
