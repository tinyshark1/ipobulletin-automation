<?php
/**
 * Taxonomies ipob_ipo (/ipo/<company>-ipo/), ipob_stock (/stock/<nse-symbol>/), ipob_index (/index/<slug>/)
 * and their term meta. All exposed in REST so the publishing pipeline can create and assign terms.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_TAXONOMIES = array(
	'ipob_ipo'   => array( 'slug' => 'ipo', 'rest' => 'ipos', 'singular' => 'IPO', 'plural' => 'IPOs' ),
	'ipob_stock' => array( 'slug' => 'stocks', 'rest' => 'stocks', 'singular' => 'Stock', 'plural' => 'Stocks' ),
	'ipob_index' => array( 'slug' => 'index', 'rest' => 'indices', 'singular' => 'Index', 'plural' => 'Indices' ),
);

const IPOB_HUBS_BOARDS   = array( 'mainboard', 'sme' );
const IPOB_HUBS_STATUSES = array( 'drhp', 'approved', 'upcoming', 'open', 'closed', 'allotted', 'listed', 'withdrawn' );
const IPOB_HUBS_DATE_KEYS = array( 'open_date', 'close_date', 'allotment_date', 'refund_date', 'listing_date' );

add_action( 'init', 'ipob_hubs_register_taxonomies', 5 );

function ipob_hubs_register_taxonomies() {
	foreach ( IPOB_HUBS_TAXONOMIES as $tax => $cfg ) {
		register_taxonomy(
			$tax,
			array( 'post' ),
			array(
				'labels'            => array(
					'name'          => $cfg['plural'],
					'singular_name' => $cfg['singular'],
					'search_items'  => 'Search ' . $cfg['plural'],
					'all_items'     => 'All ' . $cfg['plural'],
					'edit_item'     => 'Edit ' . $cfg['singular'],
					'add_new_item'  => 'Add ' . $cfg['singular'],
					'menu_name'     => $cfg['plural'],
				),
				'public'            => true,
				'hierarchical'      => false,
				'show_ui'           => true,
				'show_admin_column' => true,
				'show_in_rest'      => true,
				'rest_base'         => $cfg['rest'],
				'query_var'         => $tax,
				'rewrite'           => array( 'slug' => $cfg['slug'], 'with_front' => false ),
			)
		);
	}

	$meta = array(
		'isin'              => 'ipob_hubs_sanitize_isin',
		'nse_symbol'        => 'ipob_hubs_sanitize_symbol',
		'bse_code'          => 'ipob_hubs_sanitize_bse_code',
		'board'             => 'ipob_hubs_sanitize_board',
		'status'            => 'ipob_hubs_sanitize_status',
		'linked_stock_term' => 'sanitize_title',
	);
	foreach ( IPOB_HUBS_DATE_KEYS as $k ) {
		$meta[ $k ] = 'ipob_hubs_sanitize_date';
	}
	foreach ( array_keys( IPOB_HUBS_TAXONOMIES ) as $tax ) {
		foreach ( $meta as $key => $sanitize ) {
			register_term_meta(
				$tax,
				$key,
				array(
					'type'              => 'string',
					'single'            => true,
					'show_in_rest'      => true,
					'sanitize_callback' => $sanitize,
					'auth_callback'     => function () {
						return current_user_can( 'manage_categories' );
					},
				)
			);
		}
	}
}

function ipob_hubs_sanitize_isin( $v ) {
	$v = strtoupper( trim( (string) $v ) );
	return preg_match( '/^IN[A-Z0-9]{9}[0-9]$/', $v ) ? $v : '';
}

function ipob_hubs_sanitize_symbol( $v ) {
	$v = strtoupper( trim( (string) $v ) );
	return preg_match( '/^[A-Z0-9&\-]{1,20}$/', $v ) ? $v : '';
}

function ipob_hubs_sanitize_bse_code( $v ) {
	$v = trim( (string) $v );
	return preg_match( '/^[0-9]{6}$/', $v ) ? $v : '';
}

function ipob_hubs_sanitize_board( $v ) {
	$v = strtolower( trim( (string) $v ) );
	return in_array( $v, IPOB_HUBS_BOARDS, true ) ? $v : '';
}

function ipob_hubs_sanitize_status( $v ) {
	$v = strtolower( trim( (string) $v ) );
	return in_array( $v, IPOB_HUBS_STATUSES, true ) ? $v : '';
}

function ipob_hubs_sanitize_date( $v ) {
	$v = trim( (string) $v );
	if ( ! preg_match( '/^\d{4}-\d{2}-\d{2}$/', $v ) ) {
		return '';
	}
	list( $y, $m, $d ) = array_map( 'intval', explode( '-', $v ) );
	return checkdate( $m, $d, $y ) ? $v : '';
}

/** Term meta as an array of strings ('' when unset). */
function ipob_hubs_term_meta( $term ) {
	$out  = array();
	$keys = array_merge( array( 'isin', 'nse_symbol', 'bse_code', 'board', 'status', 'linked_stock_term' ), IPOB_HUBS_DATE_KEYS );
	foreach ( $keys as $k ) {
		$out[ $k ] = (string) get_term_meta( $term->term_id, $k, true );
	}
	return $out;
}
