<?php
/**
 * Plugin Name: IPO Bulletin Permalinks
 * Description: Serves /news/<slug>/ permalinks and 301-redirects every old URL form to the new one, with a
 *              loop-proof map, attachment->parent redirects, and /news/ 404 logging (no PII).
 * Version: 1.0.0
 * Requires PHP: 7.4
 */

defined( 'ABSPATH' ) || exit;

const IPOB_PERMALINK_MAP      = 'ipob_permalink_map';      // old_slug => new_slug (non-autoloaded)
const IPOB_PERMALINK_404_LOG  = 'ipob_permalink_404_log';  // array of {path, at}, capped

/** /news/<slug>/ resolves to the post. */
add_action( 'init', function () {
	add_rewrite_rule( '^news/([^/]+)/?$', 'index.php?name=$matches[1]', 'top' );
	if ( get_option( 'ipob_permalink_rules_version' ) !== '1.0.0' ) {
		flush_rewrite_rules( false );
		update_option( 'ipob_permalink_rules_version', '1.0.0', false );
	}
}, 1 );

/** The map, from the plan file, loaded once. */
function ipob_permalink_map() {
	static $map = null;
	if ( null !== $map ) {
		return $map;
	}
	$map = (array) get_option( IPOB_PERMALINK_MAP, array() );
	return $map;
}

/**
 * Old URL forms -> ONE 301 to the new URL. Never a chain: we always jump straight to the new URL, and we never
 * redirect /news/<slug>/ (the canonical form), so a loop is impossible by construction.
 */
add_action( 'template_redirect', function () {
	if ( ! is_404() ) {
		return;
	}
	$path = trim( (string) parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	if ( '' === $path ) {
		return;
	}
	// old forms: /YYYY/MM/<slug>.html, /YYYY/MM/<slug>/, /<slug>/, /news/<old>/
	$m = array();
	if ( preg_match( '#^\d{4}/\d{2}/([^/]+?)(?:\.html)?/?$#', $path, $m ) ) {
		$old = $m[1];
	} elseif ( preg_match( '#^news/([^/]+)/?$#', $path, $m ) ) {
		$old = $m[1];
	} elseif ( preg_match( '#^([^/]+)/?$#', $path, $m ) ) {
		$old = $m[1];
	} else {
		return;
	}

	$map = ipob_permalink_map();
	$new = isset( $map[ $old ] ) ? $map[ $old ] : null;
	if ( null === $new ) {
		// a /news/<slug>/ that is not in the map: log it for review (no PII)
		if ( str_starts_with( $path, 'news/' ) ) {
			$log = (array) get_option( IPOB_PERMALINK_404_LOG, array() );
			$log[] = array( 'path' => $path, 'at' => gmdate( 'c' ) );
			$log = array_slice( $log, -100 );
			update_option( IPOB_PERMALINK_404_LOG, $log, false );
		}
		return;   // real 404, no redirect
	}
	wp_safe_redirect( home_url( '/news/' . $new . '/' ), 301 );
	if ( ! defined( 'IPOB_TESTING' ) ) {
		exit;
	}
}, 1 );

/** Attachment pages always point at their parent post, never at an image. */
add_action( 'template_redirect', function () {
	if ( is_attachment() ) {
		$parent = get_post_parent( get_the_ID() );
		if ( $parent ) {
			wp_safe_redirect( get_permalink( $parent->ID ), 301 );
			if ( ! defined( 'IPOB_TESTING' ) ) {
				exit;
			}
		}
	}
}, 1 );

/** The canonical URL always shows the new /news/<slug>/ form. */
add_filter( 'get_canonical_url', function ( $url, $post ) {
	if ( $post instanceof WP_Post && 'post' === $post->post_type ) {
		return home_url( '/news/' . $post->post_name . '/' );
	}
	return $url;
}, 20, 2 );

/** Internal links in content that point to an old URL are rewritten to the new one (belt and braces). */
add_filter( 'the_content', function ( $content ) {
	$map = ipob_permalink_map();
	if ( ! $map ) {
		return $content;
	}
	foreach ( $map as $old => $new ) {
		$content = preg_replace( '#https?://ipobulletin\.com/(?:\d{4}/\d{2}/)?' . preg_quote( $old, '#' ) . '(?:\.html)?/?#', home_url( '/news/' . $new . '/' ), $content );
	}
	return $content;
}, 5 );

/** Where the migration sets the map from the plan CSV (non-autoloaded option). */
function ipob_permalink_import( array $pairs ) {
	update_option( IPOB_PERMALINK_MAP, $pairs, false );
}
