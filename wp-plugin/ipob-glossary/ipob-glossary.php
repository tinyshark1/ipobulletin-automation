<?php
/**
 * Plugin Name: IPO Bulletin Glossary
 * Description: A glossary custom post type at /glossary/, an A-Z index, and first-mention auto-linking with a
 *              hover/focus/tap card. Definitions are ours; every term carries a reviewed date.
 * Version: 1.0.0
 * Requires PHP: 7.4
 * License: GPL-2.0-or-later
 */

defined( 'ABSPATH' ) || exit;

const IPOB_GLOSSARY_CPT      = 'ipob_term';
const IPOB_GLOSSARY_MAXLINKS = 20;

/** The post type: /glossary/<term>/. */
add_action( 'init', function () {
	register_post_type( IPOB_GLOSSARY_CPT, array(
		'labels'        => array( 'name' => 'Glossary', 'singular_name' => 'Glossary term' ),
		'public'        => true,
		'has_archive'   => 'glossary',
		'rewrite'       => array( 'slug' => 'glossary', 'with_front' => false ),
		'supports'      => array( 'title', 'editor', 'excerpt', 'custom-fields' ),
		'show_in_rest'  => true,
		'menu_icon'     => 'dashicons-book',
	) );
}, 5 );

/** /glossary/ itself: the A-Z index, not the archive template. */
add_action( 'init', function () {
	add_rewrite_rule( '^glossary/?$', 'index.php?ipob_glossary=1', 'top' );
}, 6 );

add_filter( 'query_vars', function ( $vars ) {
	$vars[] = 'ipob_glossary';
	return $vars;
} );

add_filter( 'template_include', function ( $template ) {
	if ( get_query_var( 'ipob_glossary' ) ) {
		$found = locate_template( 'glossary-index.php' );
		if ( $found ) {
			return $found;
		}
	}
	if ( is_post_type_archive( IPOB_GLOSSARY_CPT ) ) {
		$found = locate_template( 'glossary-index.php' );
		if ( $found ) {
			return $found;
		}
	}
	if ( is_singular( IPOB_GLOSSARY_CPT ) ) {
		$found = locate_template( 'single-ipob_term.php' );
		if ( $found ) {
			return $found;
		}
	}
	return $template;
}, 50 );

/** Every term, cached per request: slug => array( title, definition, url ). */
function ipob_glossary_terms() {
	static $terms = null;
	if ( null !== $terms ) {
		return $terms;
	}
	$terms = array();
	$posts = get_posts( array( 'post_type' => IPOB_GLOSSARY_CPT, 'numberposts' => -1, 'post_status' => 'publish' ) );
	foreach ( $posts as $p ) {
		$definition = (string) get_post_meta( $p->ID, '_ipob_definition', true );
		if ( '' === $definition ) {
			$definition = wp_strip_all_tags( (string) $p->post_excerpt ?: wp_trim_words( wp_strip_all_tags( $p->post_content ), 40 ) );
		}
		$terms[ $p->post_name ] = array(
			'id'         => (int) $p->ID,
			'title'      => get_the_title( $p ),
			'definition' => $definition,
			'url'        => get_permalink( $p ),
		);
	}
	return $terms;
}

/**
 * First mention only, max 20 per page, never inside a heading, a link, code, or a table header cell.
 *
 * The HTML is split into tags and text nodes: only text nodes are rewritten, so no attribute or existing
 * markup can be damaged. Definitions ride along in a hidden div, so the card needs no extra request.
 */
function ipob_glossary_autolink( $html ) {
	if ( is_admin() || is_feed() || '' === trim( (string) $html ) ) {
		return $html;
	}
	$terms = ipob_glossary_terms();
	if ( ! $terms ) {
		return $html;
	}
	// longest first, so "cut-off price" wins over "price"
	$needles = array();
	foreach ( $terms as $slug => $t ) {
		$needles[ $t['title'] ] = $slug;
	}
	uksort( $needles, function ( $a, $b ) { return strlen( $b ) <=> strlen( $a ); } );

	$used       = array();
	$link_count = 0;
	$skip_depth = 0;                      // inside a / heading / code / th
	$parts      = preg_split( '/(<[^>]+>)/', $html, -1, PREG_SPLIT_DELIM_CAPTURE );
	$out        = '';
	foreach ( $parts as $part ) {
		if ( '' === $part ) {
			continue;
		}
		if ( '<' === $part[0] ) {
			if ( preg_match( '#^</?(a|h[1-6]|code|pre|th|script|style)\b#i', $part ) ) {
				$skip_depth += ( '/' === $part[1] ) ? -1 : 1;
				$skip_depth  = max( 0, $skip_depth );
			}
			$out .= $part;
			continue;
		}
		if ( $skip_depth > 0 ) {
			$out .= $part;
			continue;
		}
		// rewrite this text node
		foreach ( $needles as $needle => $slug ) {
			if ( $link_count >= IPOB_GLOSSARY_MAXLINKS || '' === $needle || isset( $used[ $slug ] ) ) {
				continue;
			}
			$pattern = '/(?<![\w>])(' . preg_quote( $needle, '/' ) . ')(?![\w<])/i';
			if ( ! preg_match( $pattern, $part ) ) {
				continue;
			}
			$t = $terms[ $slug ];
			$link = '<a class="ipob-term" href="' . esc_url( $t['url'] ) . '" data-term="' . esc_attr( $slug )
				. '" aria-describedby="ipob-def-' . esc_attr( $slug ) . '">$1</a>';
			$part = preg_replace( $pattern, $link, $part, 1 );
			$used[ $slug ] = true;
			$link_count++;
		}
		$out .= $part;
	}

	if ( ! $used ) {
		return $html;
	}
	// the definitions, hidden, once per page
	$out .= '<div class="ipob-defs" hidden>';
	foreach ( array_keys( $used ) as $slug ) {
		$out .= '<div id="ipob-def-' . esc_attr( $slug ) . '" data-title="' . esc_attr( $terms[ $slug ]['title'] ) . '">'
			. esc_html( $terms[ $slug ]['definition'] ) . '</div>';
	}
	$out .= '</div>';
	return $out;
}
add_filter( 'the_content', 'ipob_glossary_autolink', 20 );

/** Assets: under 2 KB of JS, no library. */
add_action( 'wp_enqueue_scripts', function () {
	if ( is_admin() ) {
		return;
	}
	wp_register_style( 'ipob-glossary', plugins_url( 'assets/glossary.css', __FILE__ ), array(), '1.0.0' );
	wp_enqueue_style( 'ipob-glossary' );
	wp_register_script( 'ipob-glossary', plugins_url( 'assets/glossary.js', __FILE__ ), array(), '1.0.0', true );
	wp_enqueue_script( 'ipob-glossary' );
} );
