<?php
/**
 * IPO archive views: /ipo/ (all, filterable by ?status=&board=&year=), /ipo/<year>/, /ipo/sme/, /ipo/mainboard/.
 * IPO term slugs always end in "-ipo", so these never collide with a hub URL.
 */

defined( 'ABSPATH' ) || exit;

add_action( 'init', 'ipob_hubs_add_rewrite_rules', 6 );

function ipob_hubs_add_rewrite_rules() {
	add_rewrite_rule( '^ipo/?$', 'index.php?ipob_hub_archive=ipo', 'top' );
	add_rewrite_rule( '^ipo/(\d{4})/?$', 'index.php?ipob_hub_archive=ipo&ipob_year=$matches[1]', 'top' );
	add_rewrite_rule( '^ipo/(sme|mainboard)/?$', 'index.php?ipob_hub_archive=ipo&ipob_board=$matches[1]', 'top' );
}

add_filter( 'query_vars', function ( $vars ) {
	return array_merge( $vars, array( 'ipob_hub_archive', 'ipob_year', 'ipob_board' ) );
} );

/**
 * ?year= on /ipo/ is our filter, but "year" is also a WordPress query var: left alone it turns the request into
 * a date archive and redirect_canonical sends /ipo/?year=2026 to /2026/. Move it to ipob_year.
 */
add_filter( 'request', function ( $vars ) {
	if ( ! empty( $vars['ipob_hub_archive'] ) && isset( $vars['year'] ) ) {
		if ( empty( $vars['ipob_year'] ) ) {
			$vars['ipob_year'] = $vars['year'];
		}
		unset( $vars['year'] );
	}
	return $vars;
} );

/** Archive filters from the path and/or query string, validated. */
function ipob_hubs_archive_filters() {
	$board  = get_query_var( 'ipob_board' ) ?: ( isset( $_GET['board'] ) ? wp_unslash( $_GET['board'] ) : '' ); // phpcs:ignore WordPress.Security.NonceVerification
	$year   = get_query_var( 'ipob_year' ) ?: ( isset( $_GET['year'] ) ? wp_unslash( $_GET['year'] ) : '' ); // phpcs:ignore WordPress.Security.NonceVerification
	$status = isset( $_GET['status'] ) ? wp_unslash( $_GET['status'] ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
	return array(
		'board'  => ipob_hubs_sanitize_board( $board ),
		'year'   => preg_match( '/^(19|20)\d{2}$/', (string) $year ) ? (string) $year : '',
		'status' => ipob_hubs_sanitize_status( $status ),
	);
}

/** Year an IPO belongs to: its open (or listing) date, else the year of its first tagged post. */
function ipob_hubs_term_year( $term, $meta ) {
	foreach ( array( 'open_date', 'listing_date', 'close_date' ) as $k ) {
		if ( $meta[ $k ] ) {
			return substr( $meta[ $k ], 0, 4 );
		}
	}
	$first = get_posts(
		array(
			'post_type'      => 'post',
			'posts_per_page' => 1,
			'orderby'        => 'date',
			'order'          => 'ASC',
			'fields'         => 'ids',
			'tax_query'      => array( array( 'taxonomy' => 'ipob_ipo', 'field' => 'term_id', 'terms' => $term->term_id ) ),
		)
	);
	return $first ? get_the_date( 'Y', $first[0] ) : '';
}

/** IPO terms for the archive, newest activity first, after filters. */
function ipob_hubs_archive_items( $filters ) {
	$cache_key = 'ipob_hubs_archive_' . md5( wp_json_encode( $filters ) . wp_cache_get_last_changed( 'terms' ) . wp_cache_get_last_changed( 'posts' ) );
	$cached    = get_transient( $cache_key );
	if ( is_array( $cached ) ) {
		return $cached;
	}
	$terms = get_terms( array( 'taxonomy' => 'ipob_ipo', 'hide_empty' => false ) );
	$items = array();
	foreach ( is_wp_error( $terms ) ? array() : $terms as $t ) {
		$meta = ipob_hubs_term_meta( $t );
		$year = ipob_hubs_term_year( $t, $meta );
		if ( ( $filters['board'] && $meta['board'] !== $filters['board'] )
			|| ( $filters['status'] && $meta['status'] !== $filters['status'] )
			|| ( $filters['year'] && $year !== $filters['year'] ) ) {
			continue;
		}
		$items[] = array(
			'term_id' => $t->term_id,
			'name'    => $t->name,
			'url'     => get_term_link( $t ),
			'board'   => $meta['board'],
			'status'  => $meta['status'],
			'year'    => $year,
			'date'    => $meta['open_date'] ?: $meta['listing_date'],
			'posts'   => (int) $t->count,
		);
	}
	usort( $items, function ( $a, $b ) {
		return strcmp( $b['date'] . $b['year'], $a['date'] . $a['year'] ) ?: strcmp( $a['name'], $b['name'] );
	} );
	set_transient( $cache_key, $items, 10 * MINUTE_IN_SECONDS );
	return $items;
}

function ipob_hubs_archive_title( $filters ) {
	$t = 'IPOs';
	if ( $filters['board'] ) {
		$t = 'sme' === $filters['board'] ? 'SME IPOs' : 'Mainboard IPOs';
	}
	if ( $filters['status'] ) {
		$t = ipob_hubs_status_label( $filters['status'] ) . ' · ' . $t;
	}
	if ( $filters['year'] ) {
		$t .= ' in ' . $filters['year'];
	}
	return $t;
}
