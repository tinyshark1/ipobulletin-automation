<?php
/**
 * Duplicate-post merges (1.2.1, owner approved per list): a duplicate post is set to DRAFT (never deleted) and
 * its old URL answers with a 301 to the post kept for that IPO. The map lives in the option
 * ipob_hubs_post_merges (path => kept post ID); each merged post also gets the meta _ipob_merged_into.
 *
 * REST (application password + edit_others_posts):
 *   GET  /wp-json/ipob/v1/post-merges                         current map
 *   POST /wp-json/ipob/v1/post-merges {merges:[{keep, from:[ids]}], dry_run}
 * The dry run validates everything and returns what would change, without changing anything.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_OPT_MERGES = 'ipob_hubs_post_merges';

function ipob_hubs_merge_path( $url ) {
	return strtolower( trim( rawurldecode( (string) wp_parse_url( $url, PHP_URL_PATH ) ), '/' ) );
}

function ipob_hubs_merge_can() {
	return function_exists( 'rest_get_authenticated_app_password' ) && rest_get_authenticated_app_password()
		&& current_user_can( 'edit_others_posts' );
}

/** Applies (or, with $dry_run, only checks) one group. Returns array( 'keep', 'merged' => [...], 'skipped' => [...] ). */
function ipob_hubs_merge_group( $keep_id, $from_ids, $dry_run ) {
	$out  = array( 'keep' => (int) $keep_id, 'merged' => array(), 'skipped' => array() );
	$keep = get_post( (int) $keep_id );
	if ( ! $keep || 'post' !== $keep->post_type || 'publish' !== $keep->post_status ) {
		$out['error'] = 'kept post missing or not published';
		return $out;
	}
	$map = get_option( IPOB_HUBS_OPT_MERGES, array() );
	foreach ( array_map( 'intval', (array) $from_ids ) as $id ) {
		$p = get_post( $id );
		if ( ! $p || 'post' !== $p->post_type || $id === (int) $keep_id ) {
			$out['skipped'][] = array( 'id' => $id, 'reason' => 'not a separate post' );
			continue;
		}
		if ( get_post_meta( $id, '_ipob_merged_into', true ) ) {
			$out['skipped'][] = array( 'id' => $id, 'reason' => 'already merged' );
			continue;
		}
		if ( 'publish' !== $p->post_status ) {
			$out['skipped'][] = array( 'id' => $id, 'reason' => 'not published' );
			continue;
		}
		$path = ipob_hubs_merge_path( get_permalink( $id ) );
		if ( ! $dry_run ) {
			$map[ $path ] = (int) $keep_id;
			update_option( IPOB_HUBS_OPT_MERGES, $map, false );   // redirect first, then unpublish
			update_post_meta( $id, '_ipob_merged_into', (int) $keep_id );
			wp_update_post( array( 'ID' => $id, 'post_status' => 'draft' ) );
		}
		$out['merged'][] = array( 'id' => $id, 'path' => '/' . $path . '/' );
	}
	return $out;
}

add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/post-merges', array(
		array(
			'methods'             => 'GET',
			'permission_callback' => 'ipob_hubs_merge_can',
			'callback'            => function () {
				return array( 'merges' => get_option( IPOB_HUBS_OPT_MERGES, array() ) );
			},
		),
		array(
			'methods'             => 'POST',
			'permission_callback' => 'ipob_hubs_merge_can',
			'callback'            => function ( WP_REST_Request $r ) {
				$dry  = rest_sanitize_boolean( $r['dry_run'] ?? true );
				$done = array();
				foreach ( (array) $r['merges'] as $g ) {
					$done[] = ipob_hubs_merge_group( $g['keep'] ?? 0, $g['from'] ?? array(), $dry );
				}
				return array( 'dry_run' => $dry, 'groups' => $done );
			},
		),
	) );
} );

// Old URL of a merged (now draft) post -> 301 to the kept post.
add_action( 'template_redirect', function () {
	if ( ! is_404() ) {
		return;
	}
	$map = get_option( IPOB_HUBS_OPT_MERGES, array() );
	if ( ! $map ) {
		return;
	}
	$path = ipob_hubs_merge_path( $_SERVER['REQUEST_URI'] ?? '' ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
	if ( isset( $map[ $path ] ) && 'publish' === get_post_status( (int) $map[ $path ] ) ) {
		wp_safe_redirect( get_permalink( (int) $map[ $path ] ), 301 );
		exit;
	}
}, 2 );
