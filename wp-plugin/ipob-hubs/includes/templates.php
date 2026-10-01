<?php
/**
 * Routes hub and archive requests to the plugin templates, wrapped in the active theme's header/footer
 * (classic themes via get_header()/get_footer(), block themes via their header/footer template parts).
 */

defined( 'ABSPATH' ) || exit;

add_filter( 'template_include', function ( $template ) {
	$view = ipob_hubs_current_view();
	if ( ! $view ) {
		return $template;
	}
	if ( 'archive' === $view['type'] ) {
		status_header( 200 );   // the archive is not a WP query object; make sure it is never a 404
	}
	return IPOB_HUBS_DIR . 'templates/page.php';
}, 99 );

add_action( 'wp_enqueue_scripts', function () {
	if ( ! ipob_hubs_current_view() ) {
		return;
	}
	wp_enqueue_style( 'ipob-hubs', IPOB_HUBS_URL . 'assets/hubs.css', array(), IPOB_HUBS_VERSION );
	wp_enqueue_script( 'ipob-hubs', IPOB_HUBS_URL . 'assets/hubs.js', array(), IPOB_HUBS_VERSION, array( 'in_footer' => true, 'strategy' => 'defer' ) );
} );

/** Body of the current view (called from templates/page.php). */
function ipob_hubs_render_body() {
	$view = ipob_hubs_current_view();
	$file = array(
		'ipo'     => 'hub-ipo.php',
		'simple'  => 'hub-simple.php',
		'archive' => 'archive-ipo.php',
	)[ $view['type'] ];
	include IPOB_HUBS_DIR . 'templates/' . $file;
}

function ipob_hubs_data_note( $block ) {
	if ( empty( $block['as_of'] ) ) {
		return '';
	}
	return '<p class="ipob-hub-asof">Data as of ' . esc_html( ipob_hubs_ist( $block['as_of'] ) ) . ' · Source: ' . esc_html( $block['source'] ) . '</p>';
}

function ipob_hubs_fmt_x( $v ) {
	return esc_html( number_format_i18n( (float) $v, 2 ) . 'x' );
}

function ipob_hubs_fmt_inr( $v ) {
	$v = (float) $v;
	return esc_html( '₹' . number_format_i18n( $v, floor( $v ) == $v ? 0 : 2 ) );
}

/** <ol> of posts, oldest first; the "newest first" toggle reverses it client-side. */
function ipob_hubs_render_posts( $posts, $heading = 'The story so far' ) {
	if ( ! $posts ) {
		return;
	}
	echo '<section class="ipob-hub-posts" aria-labelledby="ipob-hub-posts-h">';
	echo '<div class="ipob-hub-posts-head"><h2 id="ipob-hub-posts-h">' . esc_html( $heading ) . '</h2>';
	echo '<button type="button" class="ipob-hub-toggle" data-ipob-toggle aria-pressed="false">Newest first</button></div>';
	echo '<ol class="ipob-hub-timeline" data-ipob-list>';
	foreach ( $posts as $p ) {
		printf(
			'<li><time datetime="%1$s">%2$s</time> <a href="%3$s">%4$s</a></li>',
			esc_attr( get_the_date( 'c', $p ) ),
			esc_html( get_the_date( 'j M Y', $p ) ),
			esc_url( get_permalink( $p ) ),
			esc_html( get_the_title( $p ) )
		);
	}
	echo '</ol></section>';
}
