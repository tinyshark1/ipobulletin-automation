<?php
/**
 * Test-only stand-in for All in One SEO, switched on per request with the cookie fake_aioseo=1.
 * Like the real plugin on the /ipo/ archive views (index.php, so "home"), it prints the site's home title,
 * description and canonical unless its filters (aioseo_title / aioseo_description / aioseo_canonical_url /
 * aioseo_facebook_tags) are used.
 */
if ( empty( $_COOKIE['fake_aioseo'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
	return;
}

// Declared in a block (not at file level) so PHP does not hoist it above the early return.
if ( ! function_exists( 'aioseo' ) ) {
	function aioseo() {
		return null;
	}
}

add_filter( 'pre_get_document_title', function () {
	return is_home() ? apply_filters( 'aioseo_title', 'IPO Bulletin - IPO News, Updates & Analysis' ) : '';
}, 99999 );

add_action( 'wp_head', function () {
	$desc = apply_filters( 'aioseo_description', 'Site home description' );
	$url  = apply_filters( 'aioseo_canonical_url', home_url( '/' ) );
	$og   = apply_filters( 'aioseo_facebook_tags', array( 'og:title' => 'IPO Bulletin', 'og:description' => 'Site home description', 'og:url' => home_url( '/' ) ) );
	echo '<!-- fake-aioseo -->' . "\n";
	echo '<meta name="description" content="' . esc_attr( $desc ) . "\" />\n";
	echo '<link rel="canonical" href="' . esc_url( $url ) . "\" />\n";
	foreach ( $og as $k => $v ) {
		echo '<meta property="' . esc_attr( $k ) . '" content="' . esc_attr( $v ) . "\" />\n";
	}
}, 1 );
