<?php
/**
 * When a hub term's slug changes (e.g. an NSE symbol is renamed), the old slug is kept as term meta
 * `old_slug` (one row per old slug) and requests to the old URL get a 301 to the new one.
 */

defined( 'ABSPATH' ) || exit;

$GLOBALS['ipob_hubs_slug_before_edit'] = array();

add_action( 'edit_terms', function ( $term_id, $taxonomy ) {
	if ( ! isset( IPOB_HUBS_TAXONOMIES[ $taxonomy ] ) ) {
		return;
	}
	$term = get_term( $term_id, $taxonomy );
	if ( $term && ! is_wp_error( $term ) ) {
		$GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ] = $term->slug;
	}
}, 10, 2 );

add_action( 'edited_term', function ( $term_id, $tt_id, $taxonomy ) {
	if ( ! isset( IPOB_HUBS_TAXONOMIES[ $taxonomy ], $GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ] ) ) {
		return;
	}
	$old  = $GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ];
	$term = get_term( $term_id, $taxonomy );
	if ( $term && ! is_wp_error( $term ) && $old !== $term->slug ) {
		ipob_hubs_remember_old_slug( $term_id, $old );
	}
	unset( $GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ] );
}, 10, 3 );

function ipob_hubs_remember_old_slug( $term_id, $old_slug ) {
	$old_slug = sanitize_title( $old_slug );
	if ( $old_slug && ! in_array( $old_slug, get_term_meta( $term_id, 'old_slug', false ), true ) ) {
		add_term_meta( $term_id, 'old_slug', $old_slug );
	}
}

/** Term (any hub taxonomy matching $base) that used to have $slug, or null. */
function ipob_hubs_find_by_old_slug( $taxonomy, $slug ) {
	$terms = get_terms(
		array(
			'taxonomy'   => $taxonomy,
			'hide_empty' => false,
			'number'     => 1,
			'meta_query' => array( array( 'key' => 'old_slug', 'value' => sanitize_title( $slug ) ) ),
		)
	);
	return ( ! is_wp_error( $terms ) && $terms ) ? $terms[0] : null;
}

add_action( 'template_redirect', function () {
	if ( ! is_404() ) {
		return;
	}
	$path = trim( (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	foreach ( IPOB_HUBS_TAXONOMIES as $tax => $cfg ) {
		if ( preg_match( '#^' . preg_quote( $cfg['slug'], '#' ) . '/([^/]+)$#', $path, $m ) ) {
			$term = ipob_hubs_find_by_old_slug( $tax, $m[1] );
			if ( $term ) {
				$url = get_term_link( $term );
				if ( ! is_wp_error( $url ) ) {
					wp_safe_redirect( $url, 301 );
					exit;
				}
			}
		}
	}
}, 1 );
