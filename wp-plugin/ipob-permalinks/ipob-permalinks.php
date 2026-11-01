<?php
/**
 * Plugin Name:       IPO Bulletin Permalinks
 * Plugin URI:        https://ipobulletin.com/
 * Description:       High-performance, staged permalink resolution and 301 redirection with reverse mapping.
 * Version:           2.1.0
 * Author:            Team IPO Bulletin
 * Author URI:        https://ipobulletin.com/
 * License:           GPL-2.0+
 * Text Domain:       ipob-permalinks
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'IPOB_PERMALINKS_VERSION', '2.1.0' );
define( 'IPOB_PERMALINKS_DIR', plugin_dir_path( __FILE__ ) );

// Option names
define( 'IPOB_OPT_PERMALINKS_MODE', 'ipob_permalinks_mode' );             // 'off' | 'resolve' | 'pilot' | 'live'
define( 'IPOB_OPT_PERMALINKS_REVERSE', 'ipob_permalink_reverse_map' );    // path => post_id (autoload: no)
define( 'IPOB_OPT_PERMALINKS_FORWARD', 'ipob_permalink_forward_map' );    // post_id => path (autoload: no)
define( 'IPOB_OPT_PERMALINKS_PILOT', 'ipob_permalinks_pilot_ids' );       // array of post_ids (autoload: yes)
define( 'IPOB_OPT_COMPANY_ALIASES', 'ipob_company_aliases' );             // alias => canonical (autoload: yes)

// -----------------------------------------------------------------------------
// 1. Activation, Deactivation & Rewrites
// -----------------------------------------------------------------------------

register_activation_hook( __FILE__, 'ipob_permalinks_activate' );
register_deactivation_hook( __FILE__, 'ipob_permalinks_deactivate' );

function ipob_permalinks_activate() {
	if ( ! get_option( IPOB_OPT_PERMALINKS_MODE ) ) {
		add_option( IPOB_OPT_PERMALINKS_MODE, 'off', '', 'yes' );
	}
	ipob_permalinks_register_rewrites();
	flush_rewrite_rules( false );
}

function ipob_permalinks_deactivate() {
	flush_rewrite_rules( false );
}

add_action( 'init', 'ipob_permalinks_register_rewrites', 1 );

function ipob_permalinks_register_rewrites() {
	add_rewrite_tag( '%ipob_permalink_path%', '([^&]+)' );

	// Catch-all rules for the 5 permalink categories feeding %ipob_permalink_path%
	// Note: Company hubs (/ipo/<slug>-ipo) have priority and do not match multi-segment or resolve naturally
	add_rewrite_rule( '^ipo/(.+?)/?$', 'index.php?ipob_permalink_path=ipo/$matches[1]', 'top' );
	add_rewrite_rule( '^stocks/(.+?)/?$', 'index.php?ipob_permalink_path=stocks/$matches[1]', 'top' );
	add_rewrite_rule( '^index/(.+?)/?$', 'index.php?ipob_permalink_path=index/$matches[1]', 'top' );
	add_rewrite_rule( '^guides/(.+?)/?$', 'index.php?ipob_permalink_path=guides/$matches[1]', 'top' );
	add_rewrite_rule( '^news/(.+?)/?$', 'index.php?ipob_permalink_path=news/$matches[1]', 'top' );
}

add_filter( 'query_vars', function ( $vars ) {
	$vars[] = 'ipob_permalink_path';
	return $vars;
} );

// -----------------------------------------------------------------------------
// 2. Query Resolution via Reverse Map (path -> post_id)
// -----------------------------------------------------------------------------

add_action( 'parse_request', 'ipob_permalinks_parse_request', 1 );

function ipob_permalinks_parse_request( $wp ) {
	$mode = get_option( IPOB_OPT_PERMALINKS_MODE, 'off' );
	if ( 'off' === $mode ) {
		return;
	}

	if ( empty( $wp->query_vars['ipob_permalink_path'] ) ) {
		return;
	}

	$path = trim( (string) $wp->query_vars['ipob_permalink_path'], '/' );
	$post_id = ipob_permalinks_get_post_by_path( $path );

	if ( $post_id ) {
		// Set p=<post_id> to load single post natively
		$wp->query_vars['p'] = (int) $post_id;
		$wp->query_vars['post_type'] = 'post';
		unset( $wp->query_vars['ipob_permalink_path'] );
		unset( $wp->query_vars['name'] );
		unset( $wp->query_vars['category_name'] );
	}
	// If not found in map, let WordPress continue (leaves hub/taxonomy/archive routing untouched)
}

function ipob_permalinks_get_post_by_path( $path ) {
	static $reverse_map = null;
	if ( null === $reverse_map ) {
		$reverse_map = get_option( IPOB_OPT_PERMALINKS_REVERSE, array() );
		if ( ! is_array( $reverse_map ) ) {
			$reverse_map = array();
		}
	}
	$clean_path = trim( (string) $path, '/' );
	return $reverse_map[ $clean_path ] ?? null;
}

function ipob_permalinks_get_path_by_post( $post_id ) {
	static $forward_map = null;
	if ( null === $forward_map ) {
		$forward_map = get_option( IPOB_OPT_PERMALINKS_FORWARD, array() );
		if ( ! is_array( $forward_map ) ) {
			$forward_map = array();
		}
	}
	$pid = (int) $post_id;
	return $forward_map[ $pid ] ?? null;
}

// -----------------------------------------------------------------------------
// 3. Staged Scope Check (pilot / live)
// -----------------------------------------------------------------------------

function ipob_permalinks_post_in_scope( $post_id ) {
	$mode = get_option( IPOB_OPT_PERMALINKS_MODE, 'off' );
	if ( 'off' === $mode || 'resolve' === $mode ) {
		return false;
	}
	if ( 'live' === $mode ) {
		return true;
	}
	if ( 'pilot' === $mode ) {
		$pilot_ids = get_option( IPOB_OPT_PERMALINKS_PILOT, array() );
		if ( is_array( $pilot_ids ) && in_array( (int) $post_id, array_map( 'intval', $pilot_ids ), true ) ) {
			return true;
		}
	}
	return false;
}

// -----------------------------------------------------------------------------
// 4. Single 301 Redirection on template_redirect
// -----------------------------------------------------------------------------

add_action( 'template_redirect', 'ipob_permalinks_redirect_handler', 1 );

function ipob_permalinks_redirect_handler() {
	if ( is_admin() || wp_doing_ajax() || wp_doing_cron() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}

	// 1-hop Attachment Redirect -> parent post
	if ( is_attachment() ) {
		$parent_id = wp_get_post_parent_id( get_the_ID() );
		if ( $parent_id ) {
			$parent_url = get_permalink( $parent_id );
			if ( $parent_url ) {
				wp_safe_redirect( $parent_url, 301 );
				exit;
			}
		}
		return;
	}

	if ( ! is_singular( 'post' ) ) {
		return;
	}

	$post = get_queried_object();
	if ( ! $post || empty( $post->ID ) ) {
		return;
	}

	$post_id = (int) $post->ID;
	if ( ! ipob_permalinks_post_in_scope( $post_id ) ) {
		return;
	}

	$new_path = ipob_permalinks_get_path_by_post( $post_id );
	if ( ! $new_path ) {
		return;
	}

	$target_url = home_url( '/' . trim( $new_path, '/' ) . '/' );
	$current_req = $_SERVER['REQUEST_URI'] ?? '';
	$current_path = trim( (string) wp_parse_url( $current_req, PHP_URL_PATH ), '/' );
	$target_path = trim( (string) wp_parse_url( $target_url, PHP_URL_PATH ), '/' );

	// Loop guard: if already on target path, do not redirect
	if ( $current_path === $target_path ) {
		return;
	}

	// Preserve query string
	$qs = wp_parse_url( $current_req, PHP_URL_QUERY );
	if ( ! empty( $qs ) ) {
		$target_url .= '?' . $qs;
	}

	wp_safe_redirect( $target_url, 301 );
	exit;
}

// -----------------------------------------------------------------------------
// 5. Link, Canonical, OG, Sitemap & Feed Filters
// -----------------------------------------------------------------------------

function ipob_permalinks_filter_link( $url, $post ) {
	$post = get_post( $post );
	if ( ! $post || 'post' !== $post->post_type ) {
		return $url;
	}
	if ( ! ipob_permalinks_post_in_scope( $post->ID ) ) {
		return $url;
	}
	$new_path = ipob_permalinks_get_path_by_post( $post->ID );
	if ( $new_path ) {
		return home_url( '/' . trim( $new_path, '/' ) . '/' );
	}
	return $url;
}

add_filter( 'post_link', 'ipob_permalinks_filter_link', 10, 2 );
add_filter( 'post_type_link', 'ipob_permalinks_filter_link', 10, 2 );

// Canonical URL (AIOSEO & WordPress native)
add_filter( 'aioseo_canonical_url', function ( $url ) {
	if ( is_singular( 'post' ) ) {
		$post = get_queried_object();
		if ( $post && ! empty( $post->ID ) ) {
			return ipob_permalinks_filter_link( $url, $post );
		}
	}
	return $url;
}, 20 );

// Open Graph & Twitter Social Tags
add_filter( 'aioseo_facebook_tags', function ( $tags ) {
	if ( is_singular( 'post' ) && isset( $tags['og:url'] ) ) {
		$post = get_queried_object();
		if ( $post && ! empty( $post->ID ) ) {
			$tags['og:url'] = ipob_permalinks_filter_link( $tags['og:url'], $post );
		}
	}
	return $tags;
}, 20 );

add_filter( 'aioseo_twitter_tags', function ( $tags ) {
	if ( is_singular( 'post' ) && isset( $tags['twitter:url'] ) ) {
		$post = get_queried_object();
		if ( $post && ! empty( $post->ID ) ) {
			$tags['twitter:url'] = ipob_permalinks_filter_link( $tags['twitter:url'], $post );
		}
	}
	return $tags;
}, 20 );

// REST API link
add_filter( 'rest_prepare_post', function ( $response, $post ) {
	if ( isset( $response->data['link'] ) ) {
		$response->data['link'] = ipob_permalinks_filter_link( $response->data['link'], $post );
	}
	return $response;
}, 10, 2 );

// AIOSEO Sitemap URLs
add_filter( 'aioseo_sitemap_post_url', function ( $url, $post ) {
	return ipob_permalinks_filter_link( $url, $post );
}, 10, 2 );

// Single clean Breadcrumbs filter (exposes new path for existing hub/AIOSEO breadcrumbs)
add_filter( 'ipob_breadcrumb_post_url', function ( $url, $post_id ) {
	return ipob_permalinks_filter_link( $url, $post_id );
}, 10, 2 );

// -----------------------------------------------------------------------------
// 6. Publisher Integration (Automatic map entry on publish)
// -----------------------------------------------------------------------------

add_action( 'transition_post_status', function ( $new_status, $old_status, $post ) {
	if ( 'publish' === $new_status && 'post' === $post->post_type ) {
		ipob_permalinks_ensure_post_mapped( $post->ID );
	}
}, 10, 3 );

function ipob_permalinks_ensure_post_mapped( $post_id ) {
	$forward = get_option( IPOB_OPT_PERMALINKS_FORWARD, array() );
	if ( ! is_array( $forward ) ) {
		$forward = array();
	}
	if ( isset( $forward[ (int) $post_id ] ) ) {
		return $forward[ (int) $post_id ];
	}

	$post = get_post( $post_id );
	if ( ! $post ) {
		return null;
	}

	// Derive new URL for newly published post
	$slug = $post->post_name;
	$title = $post->post_title;
	$categories = wp_get_post_categories( $post->ID, array( 'fields' => 'slugs' ) );

	$type = 'news';
	if ( in_array( 'gmp-update', $categories, true ) || in_array( 'gmp-updates', $categories, true ) || preg_match( '/\b(?:gmp|grey\s*market)\b/i', $title ) ) {
		$type = 'gmp';
	} elseif ( in_array( 'subscription-update', $categories, true ) || preg_match( '/\bsubscription\b/i', $title ) ) {
		$type = 'subscription-status';
	} elseif ( preg_match( '/\ballotment\b/i', $title ) ) {
		$type = 'allotment-status';
	} elseif ( in_array( 'listing-update', $categories, true ) || preg_match( '/\blisting\b/i', $title ) ) {
		$type = 'listing';
	} elseif ( in_array( 'ipo-guides', $categories, true ) || preg_match( '/\bguide\b/i', $title ) ) {
		$type = 'guide';
	}

	if ( 'guide' === $type ) {
		$path = 'guides/' . $slug;
	} elseif ( 'news' === $type ) {
		$path = 'news/' . $slug;
	} else {
		// IPO company post
		$co_slug = $slug;
		$aliases = get_option( IPOB_OPT_COMPANY_ALIASES, array() );
		if ( ! empty( $aliases ) && isset( $aliases[ $slug ] ) ) {
			$co_slug = $aliases[ $slug ];
		}
		$path = 'ipo/' . $co_slug . '/' . $type;
	}

	// Update maps
	$reverse = get_option( IPOB_OPT_PERMALINKS_REVERSE, array() );
	if ( ! is_array( $reverse ) ) {
		$reverse = array();
	}

	// Collision check
	if ( isset( $reverse[ $path ] ) && (int) $reverse[ $path ] !== (int) $post_id ) {
		// Newest keeps canonical, older dated
		$older_id = (int) $reverse[ $path ];
		$older_post = get_post( $older_id );
		$older_date = $older_post ? gmdate( 'Y-m-d', strtotime( $older_post->post_date_gmt ) ) : 'historical';
		$older_path = $path . '/' . $older_date;

		$reverse[ $older_path ] = $older_id;
		$forward[ $older_id ] = $older_path;
	}

	$reverse[ $path ] = (int) $post_id;
	$forward[ (int) $post_id ] = $path;

	update_option( IPOB_OPT_PERMALINKS_REVERSE, $reverse, false );
	update_option( IPOB_OPT_PERMALINKS_FORWARD, $forward, false );

	return $path;
}

// -----------------------------------------------------------------------------
// 7. Importer: WP-CLI Command
// -----------------------------------------------------------------------------

if ( defined( 'WP_CLI' ) && WP_CLI ) {
	WP_CLI::add_command( 'ipob-permalinks import-csv', 'ipob_permalinks_cli_import' );
}

function ipob_permalinks_cli_import( $args, $assoc_args ) {
	if ( empty( $args[0] ) ) {
		WP_CLI::error( 'Usage: wp ipob-permalinks import-csv <path-to-csv> [--dry-run]' );
	}
	$file = $args[0];
	if ( ! file_exists( $file ) || ! is_readable( $file ) ) {
		WP_CLI::error( "File not found or unreadable: $file" );
	}

	$dry_run = isset( $assoc_args['dry-run'] );
	$handle = fopen( $file, 'r' );
	if ( ! $handle ) {
		WP_CLI::error( "Failed to open $file" );
	}

	$header = fgetcsv( $handle );
	$reverse = array();
	$forward = array();
	$count = 0;

	while ( ( $row = fgetcsv( $handle ) ) !== false ) {
		// post_id, old_url, new_url, company_slug, type, rule, collision, confidence
		if ( count( $row ) < 3 ) {
			continue;
		}
		$post_id = (int) $row[0];
		$new_url = trim( $row[2] );
		$path = trim( (string) wp_parse_url( $new_url, PHP_URL_PATH ), '/' );

		if ( $post_id > 0 && '' !== $path ) {
			$reverse[ $path ] = $post_id;
			$forward[ $post_id ] = $path;
			$count++;
		}
	}
	fclose( $handle );

	if ( $dry_run ) {
		WP_CLI::success( "[DRY-RUN] Parsed $count valid permalink mappings from $file. No database modifications made." );
		return;
	}

	update_option( IPOB_OPT_PERMALINKS_REVERSE, $reverse, false );
	update_option( IPOB_OPT_PERMALINKS_FORWARD, $forward, false );
	WP_CLI::success( "Successfully imported $count permalink mappings into reverse and forward options." );
}
