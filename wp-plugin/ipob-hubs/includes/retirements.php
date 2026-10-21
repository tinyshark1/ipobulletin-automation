<?php
/**
 * Retired posts (1.3.0): a post that must come down (e.g. an already-listed company written up as an upcoming IPO)
 * is set to DRAFT (never deleted) and its old URL answers with a 301 to the company's stock hub (/stock/<symbol>/),
 * or to /ipo/ when there is no stock hub. Posts that are already drafts can be given the redirect too.
 * The map lives in the option ipob_hubs_post_retirements (path => target path); each post gets the meta
 * _ipob_retired_to.
 *
 * REST (application password + edit_others_posts):
 *   GET  /wp-json/ipob/v1/post-retirements                    current map
 *   POST /wp-json/ipob/v1/post-retirements {items:[{id, symbol?, to?}], dry_run}
 *        to: an explicit site path ("/ipo/"); otherwise the stock hub for symbol, else /ipo/.
 * The dry run validates everything and returns what would change, without changing anything.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_OPT_RETIRED = 'ipob_hubs_post_retirements';

/** Site path to send a retired post's readers to. */
function ipob_hubs_retire_target( $symbol, $to ) {
	$to = is_string( $to ) ? trim( $to ) : '';
	if ( '' !== $to ) {
		return preg_match( '#^/[a-z0-9/%_.~-]*$#iu', $to ) && false === strpos( $to, '//' ) ? trailingslashit( $to ) : null;
	}
	$slug = sanitize_title( (string) $symbol );
	if ( $slug ) {
		$term = get_term_by( 'slug', $slug, 'ipob_stock' );
		if ( ( ! $term || is_wp_error( $term ) ) && is_string( $symbol ) && '' !== trim( $symbol ) ) {
			$found = get_terms(
				array(
					'taxonomy'   => 'ipob_stock',
					'hide_empty' => false,
					'number'     => 1,
					'meta_query' => array(
						array(
							'key'   => 'nse_symbol',
							'value' => strtoupper( trim( $symbol ) ),
						),
					),
				)
			);
			if ( ! is_wp_error( $found ) && ! empty( $found[0] ) ) {
				$term = $found[0];
			}
		}
		if ( $term && ! is_wp_error( $term ) ) {
			$link = get_term_link( $term );
			if ( ! is_wp_error( $link ) ) {
				return trailingslashit( (string) wp_parse_url( $link, PHP_URL_PATH ) );
			}
		}
	}
	return '/ipo/';
}

/** The post's public URL; for a draft, the URL it has (or had) when published, built from its slug. */
function ipob_hubs_public_url( $p ) {
	if ( 'publish' === $p->post_status ) {
		return get_permalink( $p );
	}
	if ( ! function_exists( 'get_sample_permalink' ) ) {
		require_once ABSPATH . 'wp-admin/includes/post.php';
	}
	list( $tpl, $name ) = get_sample_permalink( $p->ID );
	return str_replace( array( '%postname%', '%pagename%' ), $p->post_name ? $p->post_name : $name, $tpl );
}

/** Applies (or, with $dry_run, only checks) one item. */
function ipob_hubs_retire_item( $item, $dry_run ) {
	$id  = (int) ( $item['id'] ?? 0 );
	$p   = get_post( $id );
	$out = array( 'id' => $id );
	if ( ! $p || ! in_array( $p->post_type, array( 'post', 'page' ), true ) ) {
		return $out + array( 'skipped' => 'not a post or page' );
	}
	if ( ! in_array( $p->post_status, array( 'publish', 'draft' ), true ) ) {
		return $out + array( 'skipped' => 'status ' . $p->post_status );
	}
	$target = ipob_hubs_retire_target( $item['symbol'] ?? '', $item['to'] ?? '' );
	if ( null === $target ) {
		return $out + array( 'skipped' => 'invalid target path' );
	}
	$path = ipob_hubs_merge_path( ipob_hubs_public_url( $p ) );
	if ( '' === $path || ipob_hubs_merge_path( home_url( $target ) ) === $path ) {
		return $out + array( 'skipped' => 'no usable post URL' );
	}
	$out += array( 'path' => '/' . $path . '/', 'to' => $target, 'was' => $p->post_status );
	if ( ! $dry_run ) {
		$map          = get_option( IPOB_HUBS_OPT_RETIRED, array() );
		$map[ $path ] = $target;
		update_option( IPOB_HUBS_OPT_RETIRED, $map, false );   // redirect first, then unpublish
		update_post_meta( $id, '_ipob_retired_to', $target );
		if ( 'publish' === $p->post_status ) {
			wp_update_post( array( 'ID' => $id, 'post_status' => 'draft' ) );
		}
	}
	return $out;
}

add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/post-retirements', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => 'ipob_hubs_merge_can',
			'callback'            => function () {
				return array( 'retired' => (object) get_option( IPOB_HUBS_OPT_RETIRED, array() ) );
			},
		),
		array(
			'methods'             => 'POST',
			'permission_callback' => 'ipob_hubs_merge_can',
			'callback'            => function ( WP_REST_Request $r ) {
				$dry  = rest_sanitize_boolean( $r['dry_run'] ?? true );
				$done = array();
				foreach ( array_slice( (array) $r['items'], 0, 200 ) as $item ) {
					$done[] = ipob_hubs_retire_item( (array) $item, $dry );
				}
				return array( 'dry_run' => $dry, 'items' => $done );
			},
		),
	) );
} );

// Old URL of a retired (draft) post -> 301 to its stock hub or /ipo/. Only while the post is still not published.
add_action( 'template_redirect', function () {
	if ( ! is_404() ) {
		return;
	}
	$map = get_option( IPOB_HUBS_OPT_RETIRED, array() );
	if ( ! $map ) {
		return;
	}
	$path = ipob_hubs_merge_path( $_SERVER['REQUEST_URI'] ?? '' ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
	if ( isset( $map[ $path ] ) ) {
		wp_safe_redirect( home_url( $map[ $path ] ), 301 );
		exit;
	}
}, 3 );
