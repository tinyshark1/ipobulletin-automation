<?php
/**
 * Dynamic post-level noindex management and XML sitemap exclusion (1.3.9).
 *
 * Stores post IDs in option `ipob_noindex_ids` (array of integers) without modifying individual posts.
 * Provides filters for wp_robots, AIOSEO robots meta, AIOSEO XML sitemaps, WordPress core sitemaps,
 * and HTTP X-Robots-Tag headers.
 *
 * Removing or emptying `ipob_noindex_ids` completely undoes all noindex and sitemap exclusion directives.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_OPT_NOINDEX = 'ipob_noindex_ids';

/**
 * Seeds the option on activation or plugin update if the option does not exist or is empty.
 * Never overwrites an existing non-empty option.
 */
add_action( 'init', 'ipob_hubs_maybe_seed_noindex', 5 );

function ipob_hubs_maybe_seed_noindex() {
	$current = get_option( IPOB_HUBS_OPT_NOINDEX, null );
	if ( null === $current || false === $current || ( is_array( $current ) && empty( $current ) ) ) {
		$file = IPOB_HUBS_DIR . 'data/noindex-ids.json';
		if ( file_exists( $file ) ) {
			$raw = file_get_contents( $file );
			$ids = json_decode( $raw, true );
			if ( is_array( $ids ) && ! empty( $ids ) ) {
				update_option( IPOB_HUBS_OPT_NOINDEX, array_values( array_unique( array_map( 'intval', $ids ) ) ), false );
			}
		}
	}
}

/**
 * Checks if current request is for a post marked as noindex.
 */
function ipob_hubs_is_post_noindexed( $post_id = null ) {
	if ( ! $post_id ) {
		$post_id = get_queried_object_id();
	}
	if ( ! $post_id ) {
		return false;
	}
	$ids = get_option( IPOB_HUBS_OPT_NOINDEX, array() );
	return is_array( $ids ) && in_array( (int) $post_id, $ids, true );
}

// 1. WordPress Core wp_robots filter
add_filter( 'wp_robots', function ( $robots ) {
	if ( is_singular( 'post' ) && ipob_hubs_is_post_noindexed() ) {
		unset( $robots['index'], $robots['max-image-preview'], $robots['max-snippet'], $robots['max-video-preview'] );
		$robots['noindex'] = true;
		$robots['follow']  = true;
	}
	return $robots;
}, 25 );

// 2. AIOSEO robots meta filter
add_filter( 'aioseo_robots_meta', function ( $attributes ) {
	if ( is_singular( 'post' ) && ipob_hubs_is_post_noindexed() ) {
		if ( is_array( $attributes ) ) {
			unset( $attributes['max-snippet'], $attributes['max-image-preview'], $attributes['max-video-preview'] );
			$attributes['noindex'] = 'noindex';
			$attributes['follow']  = 'follow';
		}
	}
	return $attributes;
}, 25 );

// 3. HTTP Header X-Robots-Tag
add_action( 'template_redirect', function () {
	if ( is_singular( 'post' ) && ipob_hubs_is_post_noindexed() ) {
		header( 'X-Robots-Tag: noindex, follow', true );
	}
}, 2 );

// 4. AIOSEO sitemap entries filter (removes matching post objects/arrays)
add_filter( 'aioseo_sitemap_posts', function ( $posts ) {
	$ids = get_option( IPOB_HUBS_OPT_NOINDEX, array() );
	if ( empty( $ids ) || ! is_array( $posts ) ) {
		return $posts;
	}
	$set = array_flip( array_map( 'intval', (array) $ids ) );
	return array_values(
		array_filter(
			$posts,
			function ( $entry ) use ( $set ) {
				$pid = is_object( $entry ) ? ( $entry->ID ?? 0 ) : ( is_array( $entry ) ? ( $entry['ID'] ?? 0 ) : 0 );
				return ! isset( $set[ (int) $pid ] );
			}
		)
	);
}, 25 );

// 5. AIOSEO sitemap exclude posts filter (injects IDs into exclusion list)
add_filter( 'aioseo_sitemap_exclude_posts', function ( $excluded, $type = 'general' ) {
	$ids = get_option( IPOB_HUBS_OPT_NOINDEX, array() );
	if ( ! empty( $ids ) && is_array( $ids ) ) {
		return array_values( array_unique( array_merge( (array) $excluded, array_map( 'intval', $ids ) ) ) );
	}
	return $excluded;
}, 25, 2 );

// 6. WordPress Core XML Sitemaps query args
add_filter( 'wp_sitemaps_posts_query_args', function ( $args, $post_type ) {
	if ( 'post' === $post_type ) {
		$ids = get_option( IPOB_HUBS_OPT_NOINDEX, array() );
		if ( ! empty( $ids ) && is_array( $ids ) ) {
			$args['post__not_in'] = array_merge( $args['post__not_in'] ?? array(), array_map( 'intval', $ids ) );
		}
	}
	return $args;
}, 25, 2 );

// ---- REST API: Capability manage_options required (no public access) ---------------------
function ipob_hubs_noindex_can() {
	return current_user_can( 'manage_options' );
}

add_action( 'rest_api_init', function () {
	register_rest_route(
		'ipob/v1',
		'/post-noindex',
		array(
			array(
				'methods'             => 'GET',
				'permission_callback' => 'ipob_hubs_noindex_can',
				'callback'            => function () {
					$ids = get_option( IPOB_HUBS_OPT_NOINDEX, array() );
					return array(
						'count' => is_array( $ids ) ? count( $ids ) : 0,
						'ids'   => is_array( $ids ) ? array_values( array_map( 'intval', $ids ) ) : array(),
					);
				},
			),
			array(
				'methods'             => 'POST',
				'permission_callback' => 'ipob_hubs_noindex_can',
				'callback'            => function ( WP_REST_Request $r ) {
					$dry  = rest_sanitize_boolean( $r['dry_run'] ?? false );
					$raw  = (array) ( $r['ids'] ?? array() );
					$clean = array_values( array_unique( array_filter( array_map( 'intval', $raw ) ) ) );
					if ( ! $dry ) {
						update_option( IPOB_HUBS_OPT_NOINDEX, $clean, false );
					}
					return array(
						'saved'   => ! $dry,
						'dry_run' => $dry,
						'count'   => count( $clean ),
						'ids'     => $clean,
					);
				},
			),
			array(
				'methods'             => 'DELETE',
				'permission_callback' => 'ipob_hubs_noindex_can',
				'callback'            => function () {
					delete_option( IPOB_HUBS_OPT_NOINDEX );
					return array(
						'deleted' => true,
						'count'   => 0,
						'ids'     => array(),
					);
				},
			),
		)
	);
} );

// ---- Admin Screen: Tools -> IPOB Noindex ------------------------------------------------
add_action( 'admin_menu', function () {
	add_management_page(
		'IPOB Noindex Posts',
		'IPOB Noindex',
		'manage_options',
		'ipob-noindex',
		'ipob_hubs_noindex_admin_page'
	);
} );

function ipob_hubs_noindex_admin_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( 'Unauthorized' );
	}

	$message = '';
	if ( isset( $_POST['ipob_action'] ) && check_admin_referer( 'ipob_noindex_action', 'ipob_nonce' ) ) {
		if ( 'clear_all' === $_POST['ipob_action'] ) {
			delete_option( IPOB_HUBS_OPT_NOINDEX );
			$message = '<div class="notice notice-success is-dismissible"><p><strong>Success:</strong> All noindex IDs have been cleared. All posts have reverted to default index status.</p></div>';
		} elseif ( 'seed_default' === $_POST['ipob_action'] ) {
			delete_option( IPOB_HUBS_OPT_NOINDEX );
			ipob_hubs_maybe_seed_noindex();
			$message = '<div class="notice notice-success is-dismissible"><p><strong>Success:</strong> Default 303 noindex IDs loaded from bundled package.</p></div>';
		}
	}

	$ids   = get_option( IPOB_HUBS_OPT_NOINDEX, array() );
	$count = is_array( $ids ) ? count( $ids ) : 0;
	?>
	<div class="wrap">
		<h1>IPOB Noindex Management</h1>
		<?php echo $message; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>
		<div class="card" style="max-width: 640px; margin-top: 20px;">
			<h2>Current Noindex Status</h2>
			<p style="font-size: 16px;">
				Active Noindex Posts: <strong><?php echo (int) $count; ?></strong>
			</p>
			<p class="description">
				Posts listed here remain live at <strong>HTTP 200</strong>, but are served with <code>noindex,follow</code> robots directives and dropped from XML sitemaps to protect site crawl health.
			</p>
			<hr style="margin: 20px 0;" />
			<form method="post" style="display: flex; gap: 12px; align-items: center;">
				<?php wp_nonce_field( 'ipob_noindex_action', 'ipob_nonce' ); ?>
				<?php if ( $count > 0 ) : ?>
					<input type="hidden" name="ipob_action" value="clear_all" />
					<button type="submit" class="button button-secondary" onclick="return confirm('Clear all noindex IDs? All 303 posts will immediately become indexable.');">
						Clear All Noindex Rules
					</button>
				<?php else : ?>
					<input type="hidden" name="ipob_action" value="seed_default" />
					<button type="submit" class="button button-primary">
						Load Default 303 Noindex List
					</button>
				<?php endif; ?>
			</form>
		</div>
	</div>
	<?php
}
