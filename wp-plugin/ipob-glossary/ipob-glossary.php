<?php
/**
 * Plugin Name: IPO Bulletin Glossary
 * Description: A glossary custom post type at /glossary/, an A-Z index, and first-mention auto-linking with a
 *              hover/focus/tap card. Definitions are ours; every term carries a reviewed date.
 * Version: 1.1.4
 * Requires PHP: 7.4
 * License: GPL-2.0-or-later
 */

defined( 'ABSPATH' ) || exit;

const IPOB_GLOSSARY_CPT      = 'ipob_term';
defined( 'IPOB_GLOSSARY_MAXLINKS' ) || define( 'IPOB_GLOSSARY_MAXLINKS', 10 );
const IPOB_GLOSSARY_DATA     = __DIR__ . '/data/glossary_terms.json';
const IPOB_GLOSSARY_MIN_WORDS = 150;  // threshold: update existing if definition < this many words

/** Entity slug => external domain(s) whose outbound links are rewritten to the glossary term. */
const IPOB_GLOSSARY_ENTITY_LINKS = array(
	'sebi'   => array( 'sebi.gov.in' ),
	'nse'    => array( 'nseindia.com' ),
	'bse'    => array( 'bseindia.com' ),
	'nsdl'   => array( 'nsdl.co.in' ),
	'cdsl'   => array( 'cdslindia.com' ),
	'rbi'    => array( 'rbi.org.in' ),
	'roc'    => array( 'mca.gov.in' ),
	'npci'   => array( 'npci.org.in' ),
);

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

/**
 * Every term, cached per request.
 *
 * slug => array( title, definition, short, kind, url )
 */
function ipob_glossary_terms() {
	static $terms = null;
	if ( null !== $terms ) {
		return $terms;
	}
	$terms = array();
	$posts = get_posts( array( 'post_type' => IPOB_GLOSSARY_CPT, 'numberposts' => -1, 'post_status' => 'publish' ) );
	if ( ! empty( $posts ) ) {
		foreach ( $posts as $p ) {
			$definition = (string) get_post_meta( $p->ID, '_ipob_definition', true );
		if ( '' === $definition ) {
			$definition = wp_strip_all_tags( (string) $p->post_excerpt ?: wp_trim_words( wp_strip_all_tags( $p->post_content ), 40 ) );
		}
		$short = (string) get_post_meta( $p->ID, '_ipob_short', true );
		if ( '' === $short ) {
			$short = wp_strip_all_tags( (string) $p->post_excerpt ?: wp_trim_words( wp_strip_all_tags( $p->post_content ), 30 ) );
		}
		$kind = get_post_meta( $p->ID, '_ipob_kind', true );
		$terms[ $p->post_name ] = array(
			'id'              => (int) $p->ID,
			'title'           => get_the_title( $p ),
			'definition'      => $definition,
			'short'           => $short,
			'kind'            => $kind ?: 'term',
			'url'             => get_permalink( $p ),
			'seo_title'       => (string) get_post_meta( $p->ID, '_ipob_seo_title', true ),
			'seo_description' => (string) get_post_meta( $p->ID, '_ipob_seo_description', true ),
		);
		}
	}
	if ( empty( $terms ) && function_exists( 'ipob_glossary_load_terms' ) ) {
		$seed = ipob_glossary_load_terms();
		if ( is_array( $seed ) ) {
			foreach ( $seed as $t ) {
				$s = $t['slug'];
				$u = function_exists( 'home_url' ) ? home_url( '/glossary/' . $s . '/' ) : ( '/glossary/' . $s . '/' );
				$terms[ $s ] = array(
					'id'              => 0,
					'title'           => $t['title'],
					'definition'      => $t['definition'] ?? '',
					'short'           => $t['short'] ?? ( $t['definition'] ?? '' ),
					'kind'            => $t['kind'] ?? 'term',
					'url'             => $u,
					'seo_title'       => $t['seo_title'] ?? '',
					'seo_description' => $t['seo_description'] ?? '',
				);
			}
		}
	}
	return $terms;
}

/**
 * First mention only, max 20 per page, never inside a heading, a link, code, or a table header cell.
 *
 * Uses DOMDocument to process only text nodes, so link HTML attributes can never
 * be re-matched by subsequent term searches.
 */
function ipob_glossary_autolink( $html ) {
	if ( is_admin() || is_feed() || '' === trim( (string) $html ) ) {
		return $html;
	}
	$terms = ipob_glossary_terms();
	if ( ! $terms ) {
		return $html;
	}

	// Build needle list, longest first so "cut-off price" wins over "price".
	$needles = array();
	foreach ( $terms as $slug => $t ) {
		$title = $t['title'];
		$needles[ $title ] = $slug;
		if ( preg_match( '/^(.+?)\s*\((.+?)\)$/', $title, $m ) ) {
			$primary = trim( $m[1] );
			$alt     = trim( $m[2] );
			if ( strlen( $primary ) >= 2 && ! isset( $needles[ $primary ] ) ) {
				$needles[ $primary ] = $slug;
			}
			if ( strlen( $alt ) >= 3 && ! isset( $needles[ $alt ] ) ) {
				$needles[ $alt ] = $slug;
			}
		}
	}
	uksort( $needles, function ( $a, $b ) { return strlen( $b ) <=> strlen( $a ); } );

	$used       = array();
	$link_count = 0;
	$current_slug = '';
	if ( function_exists( 'is_singular' ) && is_singular( IPOB_GLOSSARY_CPT ) ) {
		$curr_post = function_exists( 'get_post' ) ? get_post() : null;
		if ( $curr_post && isset( $curr_post->post_name ) ) {
			$current_slug = $curr_post->post_name;
		}
	}
	if ( '' !== $current_slug ) {
		$used[ $current_slug ] = true;
	}

	$doc = new DOMDocument();
	// Suppress libxml errors from malformed HTML fragments.
	libxml_use_internal_errors( true );

	// Prepend a wrapper so loadHTML always has a single root.
	@$doc->loadHTML( '<?xml encoding="utf-8" ?><div id="ipob-glossary-wrap">' . $html . '</div>', LIBXML_HTML_NOIMPLIED | LIBXML_HTML_NODEFDTD );
	libxml_clear_errors();

	$wrap = $doc->getElementById( 'ipob-glossary-wrap' );
	if ( ! $wrap ) {
		return $html; // could not parse — return untouched
	}

	// Walk every text node, skipping those inside excluded elements.
	$skip_tags = array( 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'button', 'code', 'pre', 'th', 'script', 'style' );
	$xpath     = new DOMXPath( $doc );
	$all_text  = $xpath->query( '//text()' ) ?: array();
	$text_nodes = array();
	foreach ( $all_text as $node ) {
		$parent = $node->parentNode;
		$skip = false;
		while ( $parent && $parent instanceof DOMElement ) {
			if ( in_array( strtolower( $parent->nodeName ), $skip_tags, true ) ) {
				$skip = true;
				break;
			}
			$parent = $parent->parentNode;
		}
		if ( ! $skip ) {
			$text_nodes[] = $node;
		}
	}

	$linked_slugs = array();
	foreach ( $text_nodes as $node ) {
		if ( $link_count >= IPOB_GLOSSARY_MAXLINKS ) {
			break;
		}
		$text = $node->nodeValue;
		if ( '' === trim( $text ) ) {
			continue;
		}
		foreach ( $needles as $needle => $slug ) {
			if ( $link_count >= IPOB_GLOSSARY_MAXLINKS || '' === $needle || isset( $used[ $slug ] ) ) {
				continue;
			}
			// Whole-word match (case-insensitive).
			$pattern = '/(?<![\\w>])(' . preg_quote( $needle, '/' ) . ')(?![\\w<])/i';
			$matches = array();
			if ( ! preg_match( $pattern, $text, $matches, PREG_OFFSET_CAPTURE ) ) {
				continue;
			}
			$t = $terms[ $slug ];

			// Split the text node around the match.
			$match = $matches[1];
			$before = substr( $text, 0, $match[1] );
			$matched_text = $match[0];
			$after = substr( $text, $match[1] + strlen( $matched_text ) );

			$frag = $doc->createDocumentFragment();
			if ( '' !== $before ) {
				$frag->appendChild( $doc->createTextNode( $before ) );
			}
			$link = $doc->createElement( 'a' );
			$link->setAttribute( 'class', 'ipob-term' );
			$link->setAttribute( 'href', esc_url_raw( $t['url'] ) );
			$link->setAttribute( 'data-term', esc_attr( $slug ) );
			$link->setAttribute( 'data-kind', esc_attr( $t['kind'] ) );
			$link->setAttribute( 'aria-haspopup', 'dialog' );
			$link->setAttribute( 'aria-expanded', 'false' );
			$link->appendChild( $doc->createTextNode( $matched_text ) );
			$frag->appendChild( $link );
			if ( '' !== $after ) {
				$frag->appendChild( $doc->createTextNode( $after ) );
			}

			$node->parentNode->replaceChild( $frag, $node );

			$used[ $slug ] = true;
			$linked_slugs[ $slug ] = true;
			$link_count++;
			break; // only one link per text node (first-mention only)
		}
	}

	if ( empty( $linked_slugs ) ) {
		return $html;
	}

	// Serialize back.
	$out = '';
	foreach ( $wrap->childNodes as $child ) {
		$out .= $doc->saveHTML( $child );
	}

	// Embed short + kind + title in hidden divs, one per used term.
	$out .= '<div class="ipob-terms-data" hidden>';
	foreach ( array_keys( $linked_slugs ) as $slug ) {
		$t = $terms[ $slug ];
		$out .= '<div class="ipob-term-data" data-term="' . esc_attr( $slug ) . '" data-kind="' . esc_attr( $t['kind'] ) . '" data-title="' . esc_attr( $t['title'] ) . '">'
		        . '<span class="ipob-term-short">' . esc_html( $t['short'] ) . '</span>'
		        . '</div>';
	}
	$out .= '</div>';

	return $out;
}
add_filter( 'the_content', 'ipob_glossary_autolink', 20 );

/**
 * Link policy: rewrite outbound links to Indian financial institutions
 * (SEBI, NSE, BSE, NSDL, CDSL, RBI, ROC, NPCI) to the matching internal glossary term page.
 */
function ipob_glossary_link_policy( $html ) {
	if ( is_admin() || is_feed() || '' === trim( (string) $html ) ) {
		return $html;
	}

	$terms = ipob_glossary_terms();
	if ( empty( $terms ) ) {
		return $html;
	}

	// Build a domain => glossary-slug map.
	$domain_map = array();
	foreach ( IPOB_GLOSSARY_ENTITY_LINKS as $slug => $domains ) {
		if ( ! isset( $terms[ $slug ] ) ) {
			continue;
		}
		foreach ( $domains as $domain ) {
			$domain_map[ $domain ] = $terms[ $slug ]['url'];
		}
	}
	if ( empty( $domain_map ) ) {
		return $html;
	}

	// Match entire <a ...> opening tags.
	return preg_replace_callback(
		'/<a\b([^>]*)\bhref=(["\'])([^"\']*)\2([^>]*)>/i',
		function ( $m ) use ( $domain_map ) {
			$before_attrs  = $m[1]; // anything before href="
			$quote         = $m[2]; // " or '
			$href          = $m[3]; // the actual URL
			$after_attrs   = $m[4]; // anything after the href value

			if ( false !== strpos( $href, 'mailto:' ) || false === strpos( $href, '://' ) ) {
				return $m[0];
			}

			// Check if href points to an entity domain.
			$matched_domain = '';
			$coverage_url = '';
			foreach ( $domain_map as $domain => $url ) {
				if ( false !== strpos( $href, $domain ) ) {
					$matched_domain = $domain;
					$coverage_url   = $url;
					break;
				}
			}
			if ( '' === $matched_domain ) {
				return $m[0]; // not an entity domain — leave untouched
			}

			// Determine if this is a root/homepage link or a deep link.
			$parsed = parse_url( $href );
			$path   = isset( $parsed['path'] ) ? trim( $parsed['path'], '/' ) : '';

			if ( '' === $path ) {
				// Root link → rewrite to internal glossary page.
				$data_attr = ' data-ipob-original=' . $quote . esc_url( $href ) . $quote;
				if ( false !== strpos( $before_attrs . $after_attrs, 'data-ipob-original' ) ) {
					$data_attr = ''; // already has one, don't duplicate
				}
				return '<a' . $before_attrs . 'href=' . $quote . $coverage_url . $quote . $after_attrs . $data_attr . '>';
			} else {
				// Deep link → keep href, add target=_blank rel=noopener if not already present.
				$new_attrs   = $after_attrs;
				$has_target  = false !== strpos( $before_attrs . $after_attrs, 'target=' );
				$has_noopen  = false !== strpos( $before_attrs . $after_attrs, 'rel=' );
				if ( ! $has_target ) {
					$new_attrs .= ' target="_blank"';
				}
				if ( ! $has_noopen ) {
					if ( $has_target ) {
						$new_attrs = ' rel="noopener"' . $new_attrs;
					} else {
						$new_attrs = ' target="_blank" rel="noopener"';
					}
				}
				return '<a' . $before_attrs . 'href=' . $quote . esc_url( $href ) . $quote . $new_attrs . '>';
			}
		},
		$html
	);
}
add_filter( 'the_content', 'ipob_glossary_link_policy', 25 );

/** Assets: under 3 KB of JS, no library. */
add_action( 'wp_enqueue_scripts', function () {
	if ( is_admin() ) {
		return;
	}
	wp_register_style( 'ipob-glossary', plugins_url( 'assets/glossary.css', __FILE__ ), array(), '1.1.3' );
	wp_enqueue_style( 'ipob-glossary' );
	wp_register_script( 'ipob-glossary', plugins_url( 'assets/glossary.js', __FILE__ ), array(), '1.1.3', true );

	// Hydrate dictionary for hover/focus/tap previews everywhere
	$terms = ipob_glossary_terms();
	$dict  = array();
	foreach ( (array) $terms as $slug => $t ) {
		$dict[ $slug ] = array(
			'title' => $t['title'] ?? $slug,
			'short' => $t['short'] ?? '',
			'kind'  => $t['kind'] ?? 'term',
			'url'   => $t['url'] ?? ( function_exists( 'home_url' ) ? home_url( '/glossary/' . $slug . '/' ) : '' ),
		);
	}
	wp_add_inline_script( 'ipob-glossary', 'window.IPOB_GLOSSARY_TERMS = ' . wp_json_encode( $dict ) . ';', 'before' );
	wp_enqueue_script( 'ipob-glossary' );
} );


/* ------------------------------------------------------------------ *
 * 2. Seeder: load terms from data/glossary_terms.json
 * ------------------------------------------------------------------ */
/** Load the bundled JSON terms file. */
function ipob_glossary_load_terms() {
	$path = IPOB_GLOSSARY_DATA;
	if ( ! file_exists( $path ) ) {
		return array();
	}
	$raw  = file_get_contents( $path );
	$data = json_decode( $raw, true );
	if ( ! is_array( $data ) || ! isset( $data['terms'] ) ) {
		return array();
	}
	return $data['terms'];
}

/** Count words in a definition (fallback: strip tags from content). */
function ipob_glossary_word_count( $post_id ) {
	$def = get_post_meta( $post_id, '_ipob_definition', true );
	if ( $def ) {
		return str_word_count( wp_strip_all_tags( $def ) );
	}
	$content = get_post_field( 'post_content', $post_id );
	return str_word_count( wp_strip_all_tags( $content ) );
}

/**
 * Find duplicates of a glossary term slug (same _ipob_term_slug meta or
 * post_name variants like slug-2, slug-3), keep the oldest, trash the rest
 * and add a 301 redirect from each duplicate URL to the kept URL.
 *
 * @return array{merged:int, trashed:int}
 */
function ipob_glossary_dedupe() {
	$terms  = ipob_glossary_load_terms();
	$counts = array( 'merged' => 0, 'trashed' => 0 );

	foreach ( $terms as $term ) {
		$slug   = $term['slug'];
		$all    = array();

		// Find by _ipob_term_slug meta.
		$meta_posts = get_posts( array(
			'post_type'      => IPOB_GLOSSARY_CPT,
			'post_status'    => 'any',
			'meta_key'       => '_ipob_term_slug',
			'meta_value'     => $slug,
			'posts_per_page' => -1,
		) );
		foreach ( $meta_posts as $p ) {
			$all[ $p->ID ] = $p;
		}

		// Find by post_name variants: slug, slug-2, slug-3, etc.
		$name_posts = get_posts( array(
			'post_type'      => IPOB_GLOSSARY_CPT,
			'post_status'    => 'any',
			'name'           => $slug,
			'posts_per_page' => -1,
		) );
		foreach ( $name_posts as $p ) {
			$all[ $p->ID ] = $p;
		}

		// Also find slug-N variants.
		$all_posts = get_posts( array(
			'post_type'      => IPOB_GLOSSARY_CPT,
			'post_status'    => 'any',
			'posts_per_page' => -1,
		) );
		foreach ( $all_posts as $p ) {
			if ( preg_match( '/^' . preg_quote( $slug, '/' ) . '-\d+$/', $p->post_name ) ) {
				$all[ $p->ID ] = $p;
			}
		}

		if ( count( $all ) <= 1 ) {
			continue; // no duplicates
		}

		// Sort oldest first, keep the first.
		$dupes = array_values( $all );
		usort( $dupes, function ( $a, $b ) {
			return strcmp( $a->post_date, $b->post_date );
		} );
		$keep = array_shift( $dupes );
		$keep_url = get_permalink( $keep );

		foreach ( $dupes as $dupe ) {
			if ( $dupe->post_status === 'trash' ) {
				continue; // already trashed
			}
			wp_trash_post( $dupe->ID );
			update_post_meta( $dupe->ID, '_ipob_redirect_to', $keep_url );
			$counts['trashed']++;
			$counts['merged']++;
		}
	}

	return $counts;
}

/**
 * Idempotent seeder.
 *
 * For every slug that does not have an ipob_term post, create one.
 * For slugs that already exist, update ONLY if the existing definition
 * is fewer than IPOB_GLOSSARY_MIN_WORDS words (never overwrite
 * hand-edited, longer content).
 *
 * @return array{created:int, updated:int, skipped:int}
 */
function ipob_glossary_seed() {
	$terms  = ipob_glossary_load_terms();
	$counts = array( 'created' => 0, 'updated' => 0, 'skipped' => 0, 'merged' => 0, 'trashed' => 0 );

	// Dedupe first: trash duplicate slug posts, set 301 redirects.
	$dedupe = ipob_glossary_dedupe();
	$counts['merged']  = $dedupe['merged'];
	$counts['trashed'] = $dedupe['trashed'];

	foreach ( $terms as $term ) {
		$slug = $term['slug'];

		// Guard: if a post with this title already exists, skip (prevents duplicates when slugs differ).
		if ( post_exists( $term['title'], 'publish', IPOB_GLOSSARY_CPT ) ) {
			$counts['skipped']++;
			continue;
		}

		$existing = ipob_glossary_find_term( $slug );

		if ( $existing ) {
			$wc = ipob_glossary_word_count( $existing->ID );
			if ( $wc < IPOB_GLOSSARY_MIN_WORDS ) {
				$counts['updated'] += ipob_glossary_update_term( $existing->ID, $term );
			} else {
				$counts['skipped']++;
			}
			continue;
		}

		$post_id = ipob_glossary_create_term( $term );
		if ( $post_id ) {
			$counts['created']++;
		}
	}

	return $counts;
}

/** Build and insert a single glossary term post. */
function ipob_glossary_create_term( array $term ) {
	$content = wp_kses_post( $term['definition'] ?? '' );
	if ( $term['example'] ?? '' ) {
		$content .= "\n\nExample: " . wp_kses_post( $term['example'] );
	}

	$post_id = wp_insert_post( array(
		'post_title'   => $term['title'],
		'post_name'    => $term['slug'],
		'post_content' => $content,
		'post_excerpt' => wp_trim_words( wp_strip_all_tags( $content ), 40 ),
		'post_type'    => IPOB_GLOSSARY_CPT,
		'post_status'  => 'publish',
	), true );

	if ( ! $post_id || is_wp_error( $post_id ) ) {
		return false;
	}

	ipob_glossary_save_meta( $post_id, $term );

	return $post_id;
}

/** Update an existing glossary term post. Returns 1 on success, 0 on skip. */
function ipob_glossary_update_term( $post_id, array $term ) {
	$content = wp_kses_post( $term['definition'] ?? '' );
	if ( $term['example'] ?? '' ) {
		$content .= "\n\nExample: " . wp_kses_post( $term['example'] );
	}

	$updated = wp_update_post( array(
		'ID'           => $post_id,
		'post_title'   => $term['title'],
		'post_content' => $content,
		'post_excerpt' => wp_trim_words( wp_strip_all_tags( $content ), 40 ),
	), true );

	if ( ! $updated || is_wp_error( $updated ) ) {
		return 0;
	}

	ipob_glossary_save_meta( $post_id, $term );

	return 1;
}

/** Save all meta fields for a glossary term (shared by create + update). */
function ipob_glossary_save_meta( $post_id, array $term ) {
	update_post_meta( $post_id, '_ipob_term_slug',    $term['slug'] ?? '' );
	update_post_meta( $post_id, '_ipob_definition',   wp_kses_post( $term['definition'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_short',        wp_kses_post( $term['short'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_example',      wp_kses_post( $term['example'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_kind',         $term['kind'] ?? 'term' );
	update_post_meta( $post_id, '_ipob_reviewed',     $term['reviewed'] ?? '' );
	update_post_meta( $post_id, '_ipob_source',       $term['source'] ?? '' );
	update_post_meta( $post_id, '_ipob_official_url', $term['official_url'] ?? '' );
	update_post_meta( $post_id, '_ipob_faq',          $term['faq'] ?? array() );
	update_post_meta( $post_id, '_ipob_related',      $term['related'] ?? array() );
	if ( ! empty( $term['seo_title'] ) ) {
		update_post_meta( $post_id, '_ipob_seo_title', (string) $term['seo_title'] );
	}
	if ( ! empty( $term['seo_description'] ) ) {
		update_post_meta( $post_id, '_ipob_seo_description', (string) $term['seo_description'] );
	}
}

/**
 * Find an existing ipob_term post for a slug.
 *
 * Tries get_page_by_path first, then WP_Query fallback by post_name,
 * then post meta _ipob_term_slug.
 */
function ipob_glossary_find_term( $slug ) {
	$post = get_page_by_path( $slug, OBJECT, IPOB_GLOSSARY_CPT );
	if ( $post ) {
		return $post;
	}

	$found = get_posts( array(
		'post_type'      => IPOB_GLOSSARY_CPT,
		'post_status'    => 'any',
		'name'           => $slug,
		'posts_per_page' => 1,
	) );
	if ( ! empty( $found ) ) {
		return $found[0];
	}

	return null;
}

/**
 * Redirect from trashed duplicate URLs to the kept term page.
 */
function ipob_glossary_redirect_duplicates() {
	if ( is_admin() || ! is_singular( IPOB_GLOSSARY_CPT ) ) {
		return;
	}
	$post_id = get_the_ID();
	if ( ! $post_id ) {
		return;
	}
	$target = get_post_meta( $post_id, '_ipob_redirect_to', true );
	if ( $target ) {
		wp_redirect( $target, 301 );
		exit;
	}
}
add_action( 'template_redirect', 'ipob_glossary_redirect_duplicates' );

/** Activation hook: seed all terms on first install. */
register_activation_hook( __FILE__, function () {
	if ( ! function_exists( 'wp_insert_post' ) ) {
		return;
	}
	$counts = ipob_glossary_seed();
	update_option( 'ipob_glossary_seed_counts', $counts, false );
} );

/** Admin: show an "Import glossary terms" button. */
function ipob_glossary_admin_notice() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	if ( ! ipob_glossary_load_terms() ) {
		return;
	}
	$counts = get_option( 'ipob_glossary_seed_counts', array() );
	?>
	<div class="notice notice-info is-dismissible">
		<p>
			<strong>IPO Bulletin Glossary:</strong>
			<a href="<?php echo esc_url( admin_url( 'admin-post.php?action=ipob_glossary_import&_wpnonce=' . wp_create_nonce( 'ipob_glossary_import' ) ) ); ?>"
			   class="button button-primary">Import glossary terms</a>
			(<?php echo count( ipob_glossary_load_terms() ); ?> terms bundled: click to seed / refresh from the JSON data file.)
			<?php if ( ! empty( $counts ) ): ?>
				<br>Last run: <?php echo esc_html( $counts['created'] ); ?> created,
				<?php echo esc_html( $counts['updated'] ); ?> updated,
				<?php echo esc_html( $counts['skipped'] ); ?> skipped.
				<?php if ( ! empty( $counts['merged'] ) ): ?>
				<br><?php echo esc_html( $counts['merged'] ); ?> duplicates merged, <?php echo esc_html( $counts['trashed'] ); ?> trashed.
				<?php endif; ?>
			<?php endif; ?>
		</p>
	</div>
	<?php
}
add_action( 'admin_notices', 'ipob_glossary_admin_notice' );

/** Admin-post handler for the Import button. */
function ipob_glossary_handle_import() {
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( 'Forbidden' );
	}
	if ( ! isset( $_GET['_wpnonce'] ) || ! wp_verify_nonce( $_GET['_wpnonce'], 'ipob_glossary_import' ) ) {
		wp_die( 'Bad nonce' );
	}
	$counts = ipob_glossary_seed();
	update_option( 'ipob_glossary_seed_counts', $counts, false );

	if ( isset( $_GET['_wp_http_referer'] ) ) {
		$redirect = wp_validate_redirect( wp_unslash( $_GET['_wp_http_referer'] ), admin_url( 'plugins.php' ) );
	} else {
		$redirect = admin_url( 'plugins.php' );
	}
	wp_safe_redirect( add_query_arg( 'ipob_glossary_imported', '1', $redirect ) );
	exit;
}
add_action( 'admin_post_ipob_glossary_import', 'ipob_glossary_handle_import' );


/* ------------------------------------------------------------------ *
 * 3. Front-end: FAQPage JSON-LD + Entity Organization JSON-LD + related-term links
 * ------------------------------------------------------------------ */
/** FAQPage JSON-LD on every singular glossary term page. */
function ipob_glossary_faqpage_ld() {
	if ( ! is_singular( IPOB_GLOSSARY_CPT ) ) {
		return;
	}
	$post_id = get_the_ID();
	if ( ! $post_id ) {
		return;
	}
	$faqs = get_post_meta( $post_id, '_ipob_faq', true );
	if ( ! is_array( $faqs ) || empty( $faqs ) ) {
		return;
	}
	$questions = array();
	$answers   = array();
	foreach ( $faqs as $faq ) {
		$q = wp_strip_all_tags( (string) ( $faq['q'] ?? '' ) );
		$a = wp_kses_post( (string) ( $faq['a'] ?? '' ) );
		if ( '' === $q || '' === $a ) {
			continue;
		}
		$questions[] = $q;
		$answers[]   = $a;
	}
	if ( empty( $questions ) ) {
		return;
	}
	$schema = array(
		'@context'   => 'https://schema.org',
		'@type'      => 'FAQPage',
		'mainEntity' => array_map( function ( $q, $a ) {
			return array(
				'@type'           => 'Question',
				'name'            => $q,
				'acceptedAnswer' => array(
					'@type' => 'Answer',
					'text'  => wp_strip_all_tags( $a ),
				),
			);
		}, $questions, $answers ),
	);
	echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
}
add_action( 'wp_head', 'ipob_glossary_faqpage_ld' );

/** Organization JSON-LD on singular entity glossary pages (SEBI, NSE, BSE, etc.). */
function ipob_glossary_entity_ld() {
	if ( ! is_singular( IPOB_GLOSSARY_CPT ) ) {
		return;
	}
	$post_id = get_the_ID();
	if ( ! $post_id ) {
		return;
	}
	$kind        = get_post_meta( $post_id, '_ipob_kind', true );
	$official_url = get_post_meta( $post_id, '_ipob_official_url', true );
	if ( 'entity' !== $kind || empty( $official_url ) ) {
		return;
	}
	$name = get_the_title( $post_id );
	// Strip parenthetical suffix for a clean organisation name.
	$name = trim( preg_replace( '/\s*\([^)]+\)\s*/', '', $name ) );
	if ( empty( $name ) ) {
		$name = get_the_title( $post_id );
	}
	$schema = array(
		'@context' => 'https://schema.org',
		'@type'    => 'Organization',
		'name'     => $name,
		'url'      => $official_url,
	);
	echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
}
add_action( 'wp_head', 'ipob_glossary_entity_ld' );

/** Related-term navigation on singular glossary pages. */
function ipob_glossary_related_links( $content ) {
	if ( ! is_singular( IPOB_GLOSSARY_CPT ) ) {
		return $content;
	}
	$post_id = get_the_ID();
	if ( ! $post_id ) {
		return $content;
	}
	$related = get_post_meta( $post_id, '_ipob_related', true );
	if ( ! is_array( $related ) || empty( $related ) ) {
		return $content;
	}
	$terms = ipob_glossary_terms();
	$links = array();
	foreach ( $related as $slug ) {
		if ( isset( $terms[ $slug ] ) ) {
			$links[] = '<a class="ipob-related-term" href="' . esc_url( $terms[ $slug ]['url'] ) . '">'
				. esc_html( $terms[ $slug ]['title'] ) . '</a>';
		}
	}
	if ( empty( $links ) ) {
		return $content;
	}
	return $content . '<nav class="ipob-glossary-related" aria-label="Related terms"><h3>Related terms</h3><ul><li>'
		. implode( '</li><li>', $links ) . '</li></ul></nav>';
}
add_filter( 'the_content', 'ipob_glossary_related_links', 25 );

/**
 * DefinedTerm JSON-LD inside a DefinedTermSet on /glossary/ index page.
 * Each glossary term is described with its short definition and URL.
 */
function ipob_glossary_defined_termset_ld() {
	if ( ! is_singular( IPOB_GLOSSARY_CPT ) && ! is_post_type_archive( IPOB_GLOSSARY_CPT ) ) {
		return;
	}
	$terms = ipob_glossary_terms();
	if ( empty( $terms ) ) {
		return;
	}

	$defined_terms = array();
	foreach ( $terms as $slug => $t ) {
		$defined_terms[] = array(
			'@type'           => 'DefinedTerm',
			'termCode'        => $slug,
			'name'            => $t['title'],
			'description'     => $t['short'],
			'inDefinedTermSet' => home_url( '/glossary/' ),
			'url'             => $t['url'],
		);
	}

	$schema = array(
		'@context' => 'https://schema.org',
		'@type'    => 'DefinedTermSet',
		'name'     => 'IPO Bulletin Glossary',
		'hasPart'  => $defined_terms,
	);

	echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
}
add_action( 'wp_head', 'ipob_glossary_defined_termset_ld' );

/**
 * Single-term page SEO (A8): output seo_description and document title.
 * Falls back to current output when empty.
 */
add_action( 'wp_head', function () {
	if ( is_singular( IPOB_GLOSSARY_CPT ) ) {
		$post = get_post();
		if ( ! $post ) {
			return;
		}
		$desc = (string) get_post_meta( $post->ID, '_ipob_seo_description', true );
		if ( '' === $desc && function_exists( 'ipob_glossary_terms' ) ) {
			$terms = ipob_glossary_terms();
			$desc  = $terms[ $post->post_name ]['seo_description'] ?? '';
		}
		if ( '' === $desc ) {
			$desc = (string) get_post_meta( $post->ID, '_ipob_short', true );
		}
		if ( '' !== $desc ) {
			echo '<meta name="description" content="' . esc_attr( $desc ) . '">' . "
";
		}
	}
}, 1 );

add_filter( 'document_title_parts', function ( $title_parts ) {
	if ( is_singular( IPOB_GLOSSARY_CPT ) ) {
		$post = get_post();
		if ( $post ) {
			$seo_t = (string) get_post_meta( $post->ID, '_ipob_seo_title', true );
			if ( '' === $seo_t && function_exists( 'ipob_glossary_terms' ) ) {
				$terms = ipob_glossary_terms();
				$seo_t = $terms[ $post->post_name ]['seo_title'] ?? '';
			}
			if ( '' !== $seo_t ) {
				$title_parts['title'] = $seo_t;
				if ( false !== stripos( $seo_t, 'IPO Bulletin' ) ) {
					$title_parts['site'] = '';
				}
			}
		}
	}
	return $title_parts;
}, 50 );
