<?php
/**
 * GET /wp-json/ipob/v1/hub-preview?term=<taxonomy>:<slug>   (e.g. index:nifty-50, stock:reliance)
 * GET /wp-json/ipob/v1/hub-preview?name=<ticker label>       (e.g. "NIFTY 50", "RELIANCE", "Acme Smart Rings IPO")
 * Small, cached payload for the ticker popover: hub name + link and our latest 3-5 posts for the term.
 * Cached server-side for 5 minutes (transient, cleared when a post is published or a term changes) and
 * sent with Cache-Control: public, max-age=300 so browsers and LiteSpeed can reuse it.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_PREVIEW_TTL   = 300;
const IPOB_HUBS_PREVIEW_POSTS = 5;

add_action( 'rest_api_init', function () {
	register_rest_route(
		'ipob/v1',
		'/hub-preview',
		array(
			'methods'             => 'GET',
			'permission_callback' => '__return_true',
			'args'                => array(
				'term' => array(
					'type'              => 'string',
					'validate_callback' => function ( $v ) {
						return (bool) ipob_hubs_parse_term_key( $v );
					},
				),
				'name' => array(
					'type'              => 'string',
					'validate_callback' => function ( $v ) {
						return is_string( $v ) && strlen( $v ) <= 120 && '' !== ipob_hubs_clean_label( $v );
					},
				),
			),
			'callback'            => 'ipob_hubs_rest_preview',
		)
	);
} );

/** "ipob_index:nifty-50" (or "index:nifty-50") -> array( taxonomy, slug ), else null. */
function ipob_hubs_parse_term_key( $key ) {
	if ( ! is_string( $key ) || ! preg_match( '/^([a-z_]+):([a-z0-9\-]{1,100})$/', $key, $m ) ) {
		return null;
	}
	$tax = $m[1];
	foreach ( IPOB_HUBS_TAXONOMIES as $t => $cfg ) {
		if ( $tax === $cfg['slug'] ) {
			$tax = $t;
		}
	}
	return isset( IPOB_HUBS_TAXONOMIES[ $tax ] ) ? array( $tax, $m[2] ) : null;
}

/** Ticker label -> bare name: "NIFTY 50 25,114.30 ▲ 0.42%" -> "NIFTY 50", "RELIANCE ₹2,950" -> "RELIANCE". */
function ipob_hubs_clean_label( $label ) {
	$s = html_entity_decode( wp_strip_all_tags( (string) $label ), ENT_QUOTES, 'UTF-8' );
	$s = preg_replace( '/\s+/u', ' ', $s );
	// Cut at the first price / change token (a number with a decimal or thousands separator, a sign or an arrow).
	$s = preg_split( '/\s(?=[+\-−▲▼↑↓₹]|\(?[+\-−]?\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\(?[+\-−]?\d+\.\d+)/u', ' ' . trim( $s ) . ' ' )[0];
	return trim( $s, " \t\n\r\0\x0B:·|-" );
}

/** array( taxonomy, slug ) for a ticker label, else null. Index and stock hubs first, then IPO hubs. */
function ipob_hubs_resolve_label( $label ) {
	$name = ipob_hubs_clean_label( $label );
	if ( '' === $name ) {
		return null;
	}
	$key    = 'ipob_hubs_label_' . md5( strtolower( $name ) );
	$cached = get_transient( $key );
	if ( is_array( $cached ) ) {
		return $cached ? $cached : null;
	}
	$found = null;
	$slug  = sanitize_title( $name );
	/** Ticker spellings -> index hub slugs (the pipeline's index slugs, data/entity_map.json). */
	$aliases = apply_filters( 'ipob_hubs_ticker_aliases', array(
		'nifty'          => 'nifty-50',
		'nifty50'        => 'nifty-50',
		'nifty-bank'     => 'bank-nifty',
		'banknifty'      => 'bank-nifty',
		'bse-sensex'     => 'sensex',
		'sp-bse-sensex'  => 'sensex',
		'sensex-30'      => 'sensex',
		'finnifty'       => 'nifty-financial-services',
		'nifty-fin'      => 'nifty-financial-services',
		'nifty-midcap'   => 'nifty-midcap-100',
		'nifty-smallcap' => 'nifty-smallcap-100',
	) );
	if ( isset( $aliases[ $slug ] ) ) {
		$slug = $aliases[ $slug ];
	}
	foreach ( array( 'ipob_index', 'ipob_stock' ) as $tax ) {
		$t = get_term_by( 'slug', $slug, $tax ) ?: get_term_by( 'name', $name, $tax );
		if ( $t && ! is_wp_error( $t ) ) {
			$found = array( $tax, $t->slug );
			break;
		}
	}
	if ( ! $found && preg_match( '/^[A-Z0-9&\-]{2,20}$/', $name ) ) {
		$terms = get_terms( array( 'taxonomy' => 'ipob_stock', 'hide_empty' => false, 'number' => 1,
			'meta_query' => array( array( 'key' => 'nse_symbol', 'value' => $name ) ) ) );
		if ( $terms && ! is_wp_error( $terms ) ) {
			$found = array( 'ipob_stock', $terms[0]->slug );
		}
	}
	if ( ! $found ) {
		$base = preg_replace( '/\s+ipo$/i', '', $name );
		$t    = get_term_by( 'slug', sanitize_title( $base ) . '-ipo', 'ipob_ipo' ) ?: get_term_by( 'name', $base . ' IPO', 'ipob_ipo' );
		if ( $t && ! is_wp_error( $t ) ) {
			$found = array( 'ipob_ipo', $t->slug );
		}
	}
	set_transient( $key, $found ? $found : array(), IPOB_HUBS_PREVIEW_TTL );
	return $found;
}

function ipob_hubs_preview_payload( $tax, $slug ) {
	$cache_key = 'ipob_hubs_prev_' . md5( $tax . ':' . $slug );
	$cached    = get_transient( $cache_key );
	if ( is_array( $cached ) ) {
		return $cached;
	}
	$term = get_term_by( 'slug', $slug, $tax );
	if ( ! $term || is_wp_error( $term ) ) {
		$old  = ipob_hubs_find_by_old_slug( $tax, $slug );
		$term = $old ?: null;
	}
	if ( ! $term ) {
		return null;
	}
	$q     = new WP_Query(
		array(
			'post_type'           => 'post',
			'post_status'         => 'publish',
			'posts_per_page'      => IPOB_HUBS_PREVIEW_POSTS,
			'orderby'             => 'date',
			'order'               => 'DESC',
			'no_found_rows'       => true,
			'ignore_sticky_posts' => true,
			'tax_query'           => array( array( 'taxonomy' => $tax, 'field' => 'term_id', 'terms' => $term->term_id ) ),
		)
	);
	$posts = array();
	foreach ( $q->posts as $p ) {
		$posts[] = array(
			'title' => html_entity_decode( get_the_title( $p ), ENT_QUOTES, 'UTF-8' ),
			'url'   => get_permalink( $p ),
			'date'  => get_the_date( 'j M Y', $p ),
		);
	}
	$payload = array(
		'term'  => $tax . ':' . $term->slug,
		'name'  => $term->name,
		'kind'  => IPOB_HUBS_TAXONOMIES[ $tax ]['singular'],
		'url'   => get_term_link( $term ),
		'count' => (int) $term->count,
		'posts' => $posts,
	);
	set_transient( $cache_key, $payload, IPOB_HUBS_PREVIEW_TTL );
	return $payload;
}

function ipob_hubs_rest_preview( WP_REST_Request $req ) {
	$key     = $req['term'] ? ipob_hubs_parse_term_key( $req['term'] ) : ( $req['name'] ? ipob_hubs_resolve_label( $req['name'] ) : null );
	$payload = $key ? ipob_hubs_preview_payload( $key[0], $key[1] ) : null;
	$resp               = $payload
		? new WP_REST_Response( $payload, 200 )
		: new WP_REST_Response( array( 'code' => 'ipob_unknown_term' ), $key || $req['name'] ? 404 : 400 );
	$resp->header( 'Cache-Control', 'public, max-age=' . IPOB_HUBS_PREVIEW_TTL );
	return $resp;
}

/** Drop cached previews when content changes, so a new post shows up within the request, not after 5 min. */
function ipob_hubs_flush_previews_for_post( $post_id ) {
	foreach ( array_keys( IPOB_HUBS_TAXONOMIES ) as $tax ) {
		$terms = wp_get_post_terms( $post_id, $tax );
		foreach ( is_wp_error( $terms ) ? array() : $terms as $t ) {
			delete_transient( 'ipob_hubs_prev_' . md5( $tax . ':' . $t->slug ) );
		}
	}
}
add_action( 'set_object_terms', function ( $object_id, $terms, $tt_ids, $taxonomy ) {
	if ( isset( IPOB_HUBS_TAXONOMIES[ $taxonomy ] ) ) {
		ipob_hubs_flush_previews_for_post( $object_id );
	}
}, 10, 4 );
add_action( 'transition_post_status', function ( $new, $old, $post ) {
	if ( 'publish' === $new || 'publish' === $old ) {
		ipob_hubs_flush_previews_for_post( $post->ID );
	}
}, 10, 3 );
add_action( 'edited_term', function ( $term_id, $tt_id, $taxonomy ) {
	if ( isset( IPOB_HUBS_TAXONOMIES[ $taxonomy ] ) ) {
		$t = get_term( $term_id, $taxonomy );
		if ( $t && ! is_wp_error( $t ) ) {
			delete_transient( 'ipob_hubs_prev_' . md5( $taxonomy . ':' . $t->slug ) );
		}
	}
}, 10, 3 );
