<?php
/**
 * N22 Part 6.3 scan: List which of the latest 12 posts use generic placeholder images.
 *
 * Usage (inside WordPress / theme context):
 *   php n22/check_placeholder_images.php
 *
 * This script reads the latest 12 published posts, checks each post's featured image
 * and any <img> tags in post content for generic/placeholder chart image patterns,
 * and prints a report. Safe to run in a wp-cli eval-file context.
 */
if ( ! defined( 'ABSPATH' ) ) {
	// Running outside WordPress — stub minimally
	define( 'ABSPATH', __DIR__ );
	require_once dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4/functions.php';
}

$posts = get_posts( array(
	'numberposts' => 12,
	'post_status' => 'publish',
) );

if ( ! $posts ) {
	echo "No posts found.\n";
	exit;
}

$placeholder_count = 0;
printf( "%-6s  %-12s  %s\n", 'ID', 'Date', 'Title' );
printf( "%-6s  %-12s  %s\n", str_repeat( '-', 6 ), str_repeat( '-', 12 ), str_repeat( '-', 40 ) );

foreach ( $posts as $post ) {
	$has_placeholder = false;
	$reasons = array();

	// Check featured image
	$featured_id = (int) get_post_thumbnail_id( $post->ID );
	if ( $featured_id ) {
		$src = wp_get_attachment_image_src( $featured_id, 'full' ) ?: array( '' );
		$alt = get_post_meta( $featured_id, '_wp_attachment_image_alt', true );
		if ( function_exists( 'ipob_is_placeholder_image' ) && ipob_is_placeholder_image( $src[0] ?? '', $alt ) ) {
			$has_placeholder = true;
			$reasons[] = 'featured: ' . basename( $src[0] );
		}
	}

	// Check content images
	if ( preg_match_all( '/<img[^>]+src=["\']([^"\']+)["\'][^>]*>/i', $post->post_content, $matches ) ) {
		foreach ( $matches[1] as $i => $img_src ) {
			// Extract alt text
			$img_tag = $matches[0][$i];
			preg_match( '/alt=["\']([^"\']*)["\']/i', $img_tag, $alt_m );
			$img_alt = $alt_m[1] ?? '';
			if ( function_exists( 'ipob_is_placeholder_image' ) && ipob_is_placeholder_image( $img_src, $img_alt ) ) {
				$has_placeholder = true;
				$reasons[] = 'content: ' . $img_src;
			}
		}
	}

	if ( $has_placeholder ) {
		$placeholder_count++;
		$date = date( 'Y-m-d', strtotime( $post->post_date ) );
		$title = get_the_title( $post->ID );
		printf( "%-6d  %-12s  %s  [PLACEHOLDER: %s]\n",
			$post->ID, $date, $title, implode( '; ', $reasons ) );
	}
}

echo "\n" . str_repeat( '-', 60 ) . "\n";
printf( "Total posts checked: %d\n", count( $posts ) );
printf( "Posts with placeholder images: %d\n", $placeholder_count );
printf( "Posts with real images: %d\n", count( $posts ) - $placeholder_count );
