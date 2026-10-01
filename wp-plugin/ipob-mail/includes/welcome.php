<?php
/**
 * Welcome series state for the pipeline (tools/welcome_series.py): per subscriber hash, the IST date they were
 * first seen on the subscriber list and which welcome emails (day 0 / 2 / 5) went out. Hashes only.
 * The first live run "seeds" everyone already subscribed, so the series only goes to new subscribers.
 *
 *   GET  /wp-json/ipob/v1/mail-welcome   → { seeded, rows: { hash: { first: 'YYYY-MM-DD', sent: [0, 2] } } }
 *   POST /wp-json/ipob/v1/mail-welcome   { seed: [hash…] } | { first: { hash: date } } | { sent: { hash: [stage…] } }
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_OPT_WELCOME    = 'ipob_mail_welcome';
const IPOB_MAIL_WELCOME_STAGES = array( 0, 2, 5 );

function ipob_mail_welcome_state() {
	$w = get_option( IPOB_MAIL_OPT_WELCOME, array() );
	$w = is_array( $w ) ? $w : array();
	return array(
		'seeded' => (int) ( $w['seeded'] ?? 0 ),
		'rows'   => is_array( $w['rows'] ?? null ) ? $w['rows'] : array(),
	);
}

function ipob_mail_welcome_update( $body ) {
	$w       = ipob_mail_welcome_state();
	$changed = 0;
	$is_hash = function ( $h ) {
		return is_string( $h ) && preg_match( '/^[0-9a-f]{64}$/', $h );
	};
	if ( isset( $body['seed'] ) && is_array( $body['seed'] ) && ! $w['seeded'] ) {
		foreach ( $body['seed'] as $h ) {
			if ( $is_hash( $h ) && ! isset( $w['rows'][ $h ] ) ) {
				$w['rows'][ $h ] = array( 'first' => '', 'sent' => IPOB_MAIL_WELCOME_STAGES );   // subscribed before the series
				$changed++;
			}
		}
		$w['seeded'] = time();
	}
	foreach ( (array) ( $body['first'] ?? array() ) as $h => $date ) {
		if ( $is_hash( $h ) && ! isset( $w['rows'][ $h ] ) && is_string( $date ) && preg_match( '/^\d{4}-\d{2}-\d{2}$/', $date ) ) {
			$w['rows'][ $h ] = array( 'first' => $date, 'sent' => array() );
			$changed++;
		}
	}
	foreach ( (array) ( $body['sent'] ?? array() ) as $h => $stages ) {
		if ( $is_hash( $h ) && isset( $w['rows'][ $h ] ) ) {
			foreach ( (array) $stages as $st ) {
				if ( in_array( (int) $st, IPOB_MAIL_WELCOME_STAGES, true ) && ! in_array( (int) $st, $w['rows'][ $h ]['sent'], true ) ) {
					$w['rows'][ $h ]['sent'][] = (int) $st;
					$changed++;
				}
			}
		}
	}
	update_option( IPOB_MAIL_OPT_WELCOME, $w, false );
	return array( 'seeded' => (bool) $w['seeded'], 'tracked' => count( $w['rows'] ), 'changed' => $changed );
}

add_action( 'rest_api_init', function () {
	register_rest_route(
		'ipob/v1',
		'/mail-welcome',
		array(
			array(
				'methods'             => 'GET',
				'permission_callback' => function () {
					return current_user_can( 'edit_posts' );
				},
				'callback'            => function () {
					$w = ipob_mail_welcome_state();
					return array( 'seeded' => (bool) $w['seeded'], 'rows' => (object) $w['rows'] );
				},
			),
			array(
				'methods'             => 'POST',
				'permission_callback' => function () {
					return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
						&& current_user_can( 'edit_posts' );
				},
				'callback'            => function ( WP_REST_Request $r ) {
					$body = $r->get_json_params();
					return ipob_mail_welcome_update( is_array( $body ) ? $body : array() );
				},
			),
		)
	);
}, 100 );
