<?php
/**
 * Plugin Name: IPO Bulletin Permalinks
 * Description: v2.0.0 — Routes for /ipo/<co>/<type>/, /stocks/<co>/<slug>/, /guides/<topic>/, /news/<slug>/, /index/<name>/.
 *              post_link filter, 301 map (non-autoloaded), attachment→parent, loop-proof, canonical,
 *              BreadcrumbList JSON-LD, /news/ 404 log. No redirect chains.
 * Version: 2.0.0
 * Requires PHP: 7.4
 */

defined( 'ABSPATH' ) || exit;

const IPOB_PERMALINK_MAP_VER  = '2.0.0';
const IPOB_PERMALINK_MAP      = 'ipob_permalink_map_v2';        // old_slug => new_path
const IPOB_POST_URL_MAP       = 'ipob_post_url_map_v2';         // post_id => new_url (for post_link)
const IPOB_PERMALINK_404_LOG  = 'ipob_permalink_404_log_v2';    // array of {path, at}, capped


/* ------------------------------------------------------------------ *
 * 1. Rewrite rules for the new URL structure
 * ------------------------------------------------------------------ */
add_action( 'init', function () {
	// /ipo/<company>/<type>/  — single post about an IPO
	add_rewrite_rule(
		'^ipo/([^/]+)/(gmp|subscription-status|allotment-status|listing|review|guide|news)/?$',
		'index.php?post_type=post&name=$matches[2]&ipob_company=$matches[1]',
		'top'
	);
	// /ipo/<company>/          — IPO landing page (resolved by ipob-hubs/ipob-data)
	add_rewrite_rule(
		'^ipo/([^/]+)/?$',
		'index.php?ipob_ipo=$matches[1]',
		'top'
	);
	// /stocks/<company>/<slug>/ — single post about a stock
	add_rewrite_rule(
		'^stocks/([^/]+)/([^/]+)/?$',
		'index.php?post_type=post&name=$matches[2]&ipob_stock=$matches[1]',
		'top'
	);
	// /stocks/<company>/        — stock landing page (resolved by ipob-hubs)
	add_rewrite_rule(
		'^stocks/([^/]+)/?$',
		'index.php?ipob_stock=$matches[1]',
		'top'
	);
	// /index/<name>/            — index hub page
	add_rewrite_rule(
		'^index/([^/]+)/?$',
		'index.php?ipob_index=$matches[1]',
		'top'
	);
	// /guides/<topic>/          — evergreen guide
	add_rewrite_rule(
		'^guides/([^/]+)/?$',
		'index.php?post_type=post&name=$matches[1]&ipob_guide=1',
		'top'
	);
	// /news/<slug>/             — market-wide news post
	add_rewrite_rule(
		'^news/([^/]+)/?$',
		'index.php?post_type=post&name=$matches[1]',
		'top'
	);

	if ( get_option( 'ipob_permalink_rules_version' ) !== IPOB_PERMALINK_MAP_VER ) {
		flush_rewrite_rules( false );
		update_option( 'ipob_permalink_rules_version', IPOB_PERMALINK_MAP_VER, false );
	}
} );


/* ------------------------------------------------------------------ *
 * 2. Lazy-loaded permalink maps
 * ------------------------------------------------------------------ */
function ipob_permalink_map() {
	static $map = null;
	if ( null !== $map ) {
		return $map;
	}
	$map = (array) get_option( IPOB_PERMALINK_MAP, array() );
	return $map;
}

function ipob_post_url_map() {
	static $map = null;
	if ( null !== $map ) {
		return $map;
	}
	$map = (array) get_option( IPOB_POST_URL_MAP, array() );
	return $map;
}


/* ------------------------------------------------------------------ *
 * 3. post_link filter — use the new URL for every post
 * ------------------------------------------------------------------ */
function ipob_permalink_post_link( $link, $post_id ) {
	$url_map = ipob_post_url_map();
	if ( isset( $url_map[ $post_id ] ) ) {
		return $url_map[ $post_id ];
	}
	return $link;
}
add_filter( 'post_link', 'ipob_permalink_post_link', 20, 2 );
add_filter( 'post_type_link', 'ipob_permalink_post_link', 20, 2 );


/* ------------------------------------------------------------------ *
 * 4. 301 redirect old URL forms → new URL (loop-proof)
 *    Every old form (date-based, bare slug, old /news/ slug) jumps
 *    straight to the final canonical new URL — never to an
 *    intermediate, never to another old form.
 * ------------------------------------------------------------------ */
function ipob_permalink_handle_redirect() {
	if ( ! is_404() ) {
		return;
	}
	$path = trim( (string) parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	if ( '' === $path ) {
		return;
	}

	$map = ipob_permalink_map();
	$new = null;

	// (a) /YYYY/MM/<old-slug>.html  or  /YYYY/MM/<old-slug>/
	if ( preg_match( '#^\d{4}/\d{2}/([^/]+?)(?:\.html)?/?$#', $path, $m ) ) {
		$new = $map[ $m[1] ] ?? null;
	// (b) /news/<old-slug>/
	} elseif ( preg_match( '#^news/([^/]+)/?$#', $path, $m ) ) {
		$new = $map[ $m[1] ] ?? null;
	// (c) /<old-slug>/  (bare slug at top level)
	} elseif ( preg_match( '#^([^/]+)/?$#', $path, $m ) ) {
		$new = $map[ $m[1] ] ?? null;
	}

	if ( null !== $new ) {
		// Loop guard: never redirect if the target already matches the request
		$target_path = trim( (string) parse_url( $new, PHP_URL_PATH ), '/' );
		if ( $target_path === $path ) {
			return; // already at the canonical URL
		}
		wp_safe_redirect( $new, 301 );
		if ( ! defined( 'IPOB_TESTING' ) ) {
			exit;
		}
		return;
	}

	// (d) Unknown /news/<slug>/ → log for review (no PII)
	if ( strpos( $path, 'news/' ) === 0 ) {
		$log = (array) get_option( IPOB_PERMALINK_404_LOG, array() );
		$log[] = array( 'path' => $path, 'at' => gmdate( 'c' ) );
		$log = array_slice( $log, -100 );
		update_option( IPOB_PERMALINK_404_LOG, $log, false );
	}
}
add_action( 'template_redirect', 'ipob_permalink_handle_redirect', 1 );


/* ------------------------------------------------------------------ *
 * 5. Attachment pages → parent post (never to an image URL)
 * ------------------------------------------------------------------ */
function ipob_permalink_handle_attachment() {
	if ( is_attachment() ) {
		$parent = get_post_parent( get_the_ID() );
		if ( $parent ) {
			$new_url = ipob_permalink_post_link( get_permalink( $parent->ID ), $parent->ID );
			wp_safe_redirect( $new_url, 301 );
			if ( ! defined( 'IPOB_TESTING' ) ) {
				exit;
			}
		}
	}
}
add_action( 'template_redirect', 'ipob_permalink_handle_attachment', 1 );


/* ------------------------------------------------------------------ *
 * 6. Canonical URL — always the new form
 * ------------------------------------------------------------------ */
function ipob_permalink_canonical( $url, $post ) {
	if ( $post instanceof WP_Post && in_array( $post->post_type, array( 'post', 'page' ), true ) ) {
		$url_map = ipob_post_url_map();
		if ( isset( $url_map[ $post->ID ] ) ) {
			return $url_map[ $post->ID ];
		}
	}
	return $url;
}
add_filter( 'get_canonical_url', 'ipob_permalink_canonical', 20, 2 );
add_filter( 'wpseo_canonical', 'ipob_permalink_canonical', 20, 2 );


/* ------------------------------------------------------------------ *
 * 7. BreadcrumbList JSON-LD on every post/page
 * ------------------------------------------------------------------ */
function ipob_permalink_breadcrumbs( $output ) {
	if ( ! is_singular() ) {
		return $output;
	}
	$post = get_post();
	if ( ! $post ) {
		return $output;
	}

	$path = trim( (string) parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	$segments = array_filter( explode( '/', $path ) );

	$items = array(
		array(
			'@type' => 'ListItem',
			'position' => 1,
			'name' => 'Home',
			'item' => home_url( '/' ),
		),
	);
	$pos = 2;
	$accumulated = '';
	foreach ( $segments as $seg ) {
		$accumulated .= '/' . $seg;
		$items[] = array(
			'@type' => 'ListItem',
			'position' => $pos,
			'name' => ucwords( str_replace( '-', ' ', $seg ) ),
			'item' => home_url( $accumulated ),
		);
		$pos++;
	}

	$schema = array(
		'@context' => 'https://schema.org',
		'@type' => 'BreadcrumbList',
		'itemListElement' => $items,
	);

	// Append as a <script> block after any existing schema
	$out = $output . '<script type="application/ld+json">' . json_encode( $schema ) . '</script>';
	return $out;
}
add_filter( 'the_seo_title', 'ipob_permalink_breadcrumbs', 99 );
add_action( 'wp_head', function () {
	echo ipob_permalink_breadcrumbs( '' );
} );


/* ------------------------------------------------------------------ *
 * 8. Importer — called from the plan CSV to set both maps
 * ------------------------------------------------------------------ */
function ipob_permalink_import( array $redirect_map, array $post_url_map = null ) {
	update_option( IPOB_PERMALINK_MAP, $redirect_map, false );
	if ( null !== $post_url_map ) {
		update_option( IPOB_POST_URL_MAP, $post_url_map, false );
	}
	return true;
}

/* ------------------------------------------------------------------ *
 * 9. Publisher URL assignment (A5-PHP)
 *    On save_post, classify the title and set the new URL.
 * ------------------------------------------------------------------ */
const IPOB_PUBLISH_TYPES = array(
	'gmp', 'subscription-status', 'allotment-status', 'listing', 'review', 'guide', 'news',
);

function ipob_permalink_classify_type( string $title ): string {
	$t = strtolower( $title );
	$map = array(
		'gmp'                => array( 'gmp', 'grey market premium' ),
		'subscription-status'=> array( 'subscription', 'subscribed', 'oversubscription', 'bid' ),
		'allotment-status'   => array( 'allotment', 'allot', 'lottery', 'basis' ),
		'listing'            => array( 'listing', 'debut', 'listed', 'trading', 'listing day' ),
		'review'             => array( 'review', 'analysis', 'valuation', 'results', 'profit', 'earnings', 'target price', 'peer' ),
		'guide'              => array( 'how to', 'how-to', 'guide', 'explained', 'what is', 'beginner', '101', 'step by step', 'demystify' ),
	);
	foreach ( $map as $type => $kws ) {
		foreach ( $kws as $kw ) {
			if ( strpos( $t, $kw ) !== false ) {
				return $type;
			}
		}
	}
	return 'news';
}

function ipob_permalink_classify_company( string $title ): ?array {
	$aliases = get_option( 'ipob_company_aliases', array() );
	if ( empty( $aliases ) ) {
		return null;
	}
	$title_lower = strtolower( html_entity_decode( $title ) );
	$best = null;
	$best_len = 0;
	foreach ( $aliases as $entry ) {
		foreach ( $entry['aliases'] as $alias ) {
			if ( strlen( $alias ) < 3 ) {
				continue;
			}
			$pos = strpos( $title_lower, $alias );
			if ( $pos !== false ) {
				if ( strlen( $alias ) > $best_len ) {
					$best = $entry;
					$best_len = strlen( $alias );
				}
			}
		}
	}
	if ( $best ) {
		return $best;
	}
	return null;
}

function ipob_permalink_slugify( string $title ): string {
	$t = strtolower( html_entity_decode( $title ) );
	$t = preg_replace( '/[^\w\s-]/', ' ', $t );
	$stop = array( 'the','a','an','and','or','of','to','in','on','for','with','at','by','from','is','are',
		'was','were','be','been','as','it','its','this','that','these','those','your','you','we','our',
		'ipo','sme','ltd','limited','update','news','today','latest','how','what','why','when','get',
		'all','about','upcoming','live','check','status','review' );
	$words = preg_split( '/[\s-]+/', $t, -1, PREG_SPLIT_NO_EMPTY );
	$words = array_filter( $words, function( $w ) use ( $stop ) {
		return $w !== '' && !in_array( $w, $stop ) && !( ctype_digit( $w ) && strlen( $w ) >= 4 );
	} );
	$words = array_slice( $words, 0, 6 );
	$slug = preg_replace( '/-+/', '-', implode( '-', $words ) );
	return rtrim( substr( $slug, 0, 60 ), '-' );
}

function ipob_permalink_build_url( array $company, string $title, string $ptype ): string {
	$slug = $company['slug'];
	$ctype = $company['ctype'];
	$base = home_url( '/' );
	if ( $ctype === 'ipo' ) {
		return $base . "ipo/{$slug}/{$ptype}/";
	} elseif ( $ctype === 'stock' || $ctype === 'listed' ) {
		$pslug = ipob_permalink_slugify( $title );
		return $base . "stocks/{$slug}/{$pslug}/";
	} elseif ( $ctype === 'index' ) {
		$pslug = ipob_permalink_slugify( $title );
		return $base . "index/{$slug}/{$pslug}/";
	}
	return $base . 'news/' . ipob_permalink_slugify( $title ) . '/';
}

function ipob_permalink_assign_at_publish( int $post_id, object $post ) {
	// Only for published posts
	if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) { return; }
	if ( defined( 'DOING_AJAX' ) && DOING_AJAX ) { return; }
	if ( wp_is_post_revision( $post_id ) ) { return; }
	if ( $post->post_status !== 'publish' ) { return; }
	if ( $post->post_type !== 'post' ) { return; }

	// Skip if already has a URL map entry
	$url_map = ipob_post_url_map();
	if ( isset( $url_map[ $post_id ] ) ) { return; }

	$title = $post->post_title;
	$company = ipob_permalink_classify_company( $title );
	if ( $company ) {
		$ptype = ipob_permalink_classify_type( $title );
		$new_url = ipob_permalink_build_url( $company, $title, $ptype );
	} else {
		$ptype = ipob_permalink_classify_type( $title );
		$new_url = home_url( '/news/' . ipob_permalink_slugify( $title ) . '/' );
	}

	// Collision resolution
	$existing = array_values( $url_map );
	$suffix = 2;
	while ( in_array( $new_url, $existing, true ) ) {
		$path = rtrim( trim( parse_url( $new_url, PHP_URL_PATH ), '/' ), '/' );
		$new_url = home_url( '/' . $path . "-{$suffix}/" );
		$suffix++;
	}

	$url_map[ $post_id ] = $new_url;
	update_option( IPOB_POST_URL_MAP, $url_map, false );
}
add_action( 'save_post', 'ipob_permalink_assign_at_publish', 20, 2 );
