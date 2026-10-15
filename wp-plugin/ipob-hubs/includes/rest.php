<?php
/**
 * GET /wp-json/ipob/v1/lookup?taxonomy=ipob_ipo&isin=...|symbol=...|slug=...
 * Lets the publishing pipeline find an existing hub term by ISIN (preferred), NSE symbol or slug,
 * including slugs the term used to have, before creating a new one. Read-only; term ids are public.
 */

defined( 'ABSPATH' ) || exit;

add_action( 'rest_api_init', function () {
	register_rest_route(
		'ipob/v1',
		'/lookup',
		array(
			'methods'             => 'GET',
			'permission_callback' => '__return_true',
			'args'                => array(
				'taxonomy' => array( 'required' => true, 'enum' => array_keys( IPOB_HUBS_TAXONOMIES ) ),
				'isin'     => array( 'type' => 'string' ),
				'symbol'   => array( 'type' => 'string' ),
				'slug'     => array( 'type' => 'string' ),
				'name'     => array( 'type' => 'string' ),
			),
			'callback'            => 'ipob_hubs_rest_lookup',
		)
	);
} );

function ipob_hubs_rest_lookup( WP_REST_Request $req ) {
	$tax  = $req['taxonomy'];
	$term = null;
	$by   = '';
	$isin = ipob_hubs_sanitize_isin( (string) $req['isin'] );
	$sym  = ipob_hubs_sanitize_symbol( (string) $req['symbol'] );
	$slug = sanitize_title( (string) $req['slug'] );
	$name = sanitize_text_field( (string) ( $req['name'] ?? '' ) );

	$by_meta = function ( $key, $value ) use ( $tax ) {
		$t = get_terms(
			array( 'taxonomy' => $tax, 'hide_empty' => false, 'number' => 1, 'meta_query' => array( array( 'key' => $key, 'value' => $value ) ) )
		);
		return ( ! is_wp_error( $t ) && $t ) ? $t[0] : null;
	};

	if ( $isin && ( $term = $by_meta( 'isin', $isin ) ) ) {
		$by = 'isin';
	} elseif ( $sym && ( $term = $by_meta( 'nse_symbol', $sym ) ) ) {
		$by = 'symbol';
	} elseif ( $slug ) {
		$t = get_term_by( 'slug', $slug, $tax );
		if ( $t && ! is_wp_error( $t ) ) {
			$term = $t;
			$by   = 'slug';
		} elseif ( $term = ipob_hubs_find_by_old_slug( $tax, $slug ) ) {
			$by = 'old_slug';
		}
	}

	// Name fallback to prevent duplicate term creation when slug format differs slightly
	if ( ! $term && $name ) {
		$t = get_term_by( 'name', $name, $tax );
		if ( $t && ! is_wp_error( $t ) ) {
			$term = $t;
			$by   = 'name';
		} else {
			$clean = trim( preg_replace( '/\b(limited|ltd|pvt|private)\b\.?/i', '', $name ) );
			foreach ( array( $clean, $clean . ' IPO' ) as $variant ) {
				$t = get_term_by( 'name', $variant, $tax );
				if ( $t && ! is_wp_error( $t ) ) {
					$term = $t;
					$by   = 'name_variant';
					break;
				}
			}
		}
	}

	if ( ! $term ) {
		return new WP_REST_Response( array( 'found' => false ), 200 );
	}
	return new WP_REST_Response(
		array(
			'found' => true,
			'by'    => $by,
			'id'    => $term->term_id,
			'slug'  => $term->slug,
			'name'  => $term->name,
			'link'  => get_term_link( $term ),
		),
		200
	);
}
