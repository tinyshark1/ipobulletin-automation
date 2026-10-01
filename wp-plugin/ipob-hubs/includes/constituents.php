<?php
/**
 * Index constituents and stock sectors (Phase 2).
 *   ipob_index term meta: constituents (comma-separated NSE symbols), constituents_as_of (YYYY-MM-DD),
 *                         constituents_source (URL of the official list)
 *   ipob_stock term meta: sector (industry as published with the index list)
 * Written by tools/sync_index_constituents.py (dry run by default) through the core REST API.
 * The index hub lists the constituents (linked to stock hubs that exist); a stock hub names its indices.
 */

defined( 'ABSPATH' ) || exit;

add_action( 'init', function () {
	$auth = function () {
		return current_user_can( 'manage_categories' );
	};
	$index_meta = array(
		'constituents'        => 'ipob_hubs_sanitize_symbol_list',
		'constituents_as_of'  => 'ipob_hubs_sanitize_date',
		'constituents_source' => 'esc_url_raw',
	);
	foreach ( $index_meta as $key => $sanitize ) {
		register_term_meta( 'ipob_index', $key, array( 'type' => 'string', 'single' => true, 'show_in_rest' => true,
			'sanitize_callback' => $sanitize, 'auth_callback' => $auth ) );
	}
	register_term_meta( 'ipob_stock', 'sector', array( 'type' => 'string', 'single' => true, 'show_in_rest' => true,
		'sanitize_callback' => 'ipob_hubs_sanitize_sector', 'auth_callback' => $auth ) );
}, 6 );

function ipob_hubs_sanitize_symbol_list( $v ) {
	$out = array();
	foreach ( preg_split( '/[\s,]+/', strtoupper( (string) $v ) ) as $sym ) {
		$sym = ipob_hubs_sanitize_symbol( $sym );
		if ( $sym && ! in_array( $sym, $out, true ) ) {
			$out[] = $sym;
		}
	}
	return implode( ',', array_slice( $out, 0, 500 ) );
}

function ipob_hubs_sanitize_sector( $v ) {
	return substr( trim( preg_replace( '/\s+/', ' ', sanitize_text_field( (string) $v ) ) ), 0, 80 );
}

function ipob_hubs_symbols( $term ) {
	$raw = (string) get_term_meta( $term->term_id, 'constituents', true );
	return '' === $raw ? array() : explode( ',', $raw );
}

/** Stock terms keyed by NSE symbol, for the given symbols. */
function ipob_hubs_stock_terms_by_symbol( $symbols ) {
	if ( ! $symbols ) {
		return array();
	}
	$terms = get_terms( array(
		'taxonomy'   => 'ipob_stock',
		'hide_empty' => false,
		'meta_query' => array( array( 'key' => 'nse_symbol', 'value' => $symbols, 'compare' => 'IN' ) ),
	) );
	$out = array();
	foreach ( is_wp_error( $terms ) ? array() : $terms as $t ) {
		$out[ (string) get_term_meta( $t->term_id, 'nse_symbol', true ) ] = $t;
	}
	return $out;
}

/** Constituent rows for an index hub: symbol, name, sector, url (stock hub, only when it has coverage). */
function ipob_hubs_index_constituents( $term ) {
	$symbols = ipob_hubs_symbols( $term );
	$stocks  = ipob_hubs_stock_terms_by_symbol( $symbols );
	$rows    = array();
	foreach ( $symbols as $sym ) {
		$t      = $stocks[ $sym ] ?? null;
		$rows[] = array(
			'symbol' => $sym,
			'name'   => $t ? $t->name : $sym,
			'sector' => $t ? (string) get_term_meta( $t->term_id, 'sector', true ) : '',
			'url'    => $t && $t->count > 0 ? get_term_link( $t ) : '',
			'count'  => $t ? (int) $t->count : 0,
		);
	}
	usort( $rows, function ( $a, $b ) {
		return strcasecmp( $a['name'], $b['name'] );
	} );
	return $rows;
}

/** Index terms that list this stock's NSE symbol. */
function ipob_hubs_stock_indices( $term ) {
	$sym = (string) get_term_meta( $term->term_id, 'nse_symbol', true );
	if ( '' === $sym ) {
		return array();
	}
	$terms = get_terms( array(
		'taxonomy'   => 'ipob_index',
		'hide_empty' => false,
		'meta_query' => array( array( 'key' => 'constituents', 'value' => $sym, 'compare' => 'LIKE' ) ),
	) );
	return array_values( array_filter( is_wp_error( $terms ) ? array() : $terms, function ( $t ) use ( $sym ) {
		return in_array( $sym, ipob_hubs_symbols( $t ), true );
	} ) );
}
