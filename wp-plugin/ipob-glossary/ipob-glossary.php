<?php
/**
 * Plugin Name: IPO Bulletin Glossary
 * Description: A glossary custom post type at /glossary/, an A-Z index, and first-mention auto-linking with a
 *              hover/focus/tap card. Definitions are ours; every term carries a reviewed date.
 * Version: 1.0.3
 * Requires PHP: 7.4
 * License: GPL-2.0-or-later
 */

defined( 'ABSPATH' ) || exit;

const IPOB_GLOSSARY_CPT      = 'ipob_term';
defined( 'IPOB_GLOSSARY_MAXLINKS' ) || define( 'IPOB_GLOSSARY_MAXLINKS', 20 );
const IPOB_GLOSSARY_DATA     = __DIR__ . '/data/glossary_terms.json';
const IPOB_GLOSSARY_MIN_WORDS = 150;  // threshold: update existing if definition < this many words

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
	wp_register_style( 'ipob-glossary', plugins_url( 'assets/glossary.css', __FILE__ ), array(), '1.0.1' );
	wp_enqueue_style( 'ipob-glossary' );
	wp_register_script( 'ipob-glossary', plugins_url( 'assets/glossary.js', __FILE__ ), array(), '1.0.2', true );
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
	$counts = array( 'created' => 0, 'updated' => 0, 'skipped' => 0 );

	foreach ( $terms as $term ) {
		$slug     = $term['slug'];
		$existing = get_page_by_path( $slug, array( 'post_type' => IPOB_GLOSSARY_CPT ) );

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

	update_post_meta( $post_id, '_ipob_definition',   wp_kses_post( $term['definition'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_example',      wp_kses_post( $term['example'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_reviewed',     $term['reviewed'] ?? '' );
	update_post_meta( $post_id, '_ipob_source',       $term['source'] ?? '' );
	update_post_meta( $post_id, '_ipob_faq',          $term['faq'] ?? array() );
	update_post_meta( $post_id, '_ipob_related',      $term['related'] ?? array() );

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

	update_post_meta( $post_id, '_ipob_definition',   wp_kses_post( $term['definition'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_example',      wp_kses_post( $term['example'] ?? '' ) );
	update_post_meta( $post_id, '_ipob_reviewed',     $term['reviewed'] ?? '' );
	update_post_meta( $post_id, '_ipob_source',       $term['source'] ?? '' );
	update_post_meta( $post_id, '_ipob_faq',          $term['faq'] ?? array() );
	update_post_meta( $post_id, '_ipob_related',      $term['related'] ?? array() );

	return 1;
}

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
			(51 terms bundled: click to seed / refresh from the JSON data file.)
			<?php if ( ! empty( $counts ) ): ?>
				<br>Last run: <?php echo esc_html( $counts['created'] ); ?> created,
				<?php echo esc_html( $counts['updated'] ); ?> updated,
				<?php echo esc_html( $counts['skipped'] ); ?> skipped.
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
 * 3. Front-end: FAQPage JSON-LD + related-term links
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
