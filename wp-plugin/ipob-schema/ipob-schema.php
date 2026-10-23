<?php
/**
 * Plugin Name: IPOB Schema & Structured Data
 * Plugin URI: https://ipobulletin.com/
 * Description: High-precision Schema.org JSON-LD structured data engine for IPO Bulletin. Emits NewsArticle/Article on posts, single Organization and WebSite nodes, BreadcrumbList, and conditional FAQPage only when visible FAQs exist. Seamlessly integrates with or deduplicates AIOSEO.
 * Version: 1.0.1
 * Author: Team IPO Bulletin
 * Author URI: https://ipobulletin.com/about-us/
 * License: GPLv2 or later
 * Requires at least: 5.8
 * Requires PHP: 7.4
 */

defined( 'ABSPATH' ) || exit;

/**
 * Check if AIOSEO or an external SEO plugin is active.
 *
 * @return bool
 */
function ipob_schema_has_aioseo() {
	return defined( 'AIOSEO_VERSION' )
		|| class_exists( 'AIOSEO\\Plugin\\AIOSEO' )
		|| function_exists( 'aioseo' );
}

/**
 * Check if any SEO plugin is active.
 *
 * @return bool
 */
function ipob_schema_any_seo_plugin_active() {
	return ipob_schema_has_aioseo()
		|| defined( 'WPSEO_VERSION' )
		|| defined( 'RANK_MATH_VERSION' );
}

/**
 * Extract real, visible FAQ Question & Answer pairs from post HTML content.
 * Returns array of ['question' => '...', 'answer' => '...'] only if visible.
 *
 * @param string $content HTML content.
 * @return array
 */
function ipob_schema_extract_visible_faqs( $content ) {
	if ( empty( $content ) || ! is_string( $content ) ) {
		return array();
	}

	$faqs = array();

	// 1. Check for standard accordion/details markup
	if ( preg_match_all( '#<details[^>]*>\s*<summary[^>]*>(.*?)</summary>\s*(.*?)\s*</details>#si', $content, $matches, PREG_SET_ORDER ) ) {
		foreach ( $matches as $m ) {
			$q = trim( wp_strip_all_tags( $m[1] ) );
			$a = trim( wp_strip_all_tags( $m[2] ) );
			if ( strlen( $q ) > 5 && strlen( $a ) > 15 ) {
				$faqs[] = array( 'question' => $q, 'answer' => $a );
			}
		}
	}

	// 2. Check for H2/H3 FAQ section followed by question headings and paragraph answers
	if ( empty( $faqs ) && preg_match( '#<h[23][^>]*>[^<]*(?:Frequently Asked Questions|FAQ)[^<]*</h[23]>(.*?)(?=<h[12]|$|</article|</main)#si', $content, $sec ) ) {
		$faq_block = $sec[1];
		if ( preg_match_all( '#<h[34][^>]*>(.*?)</h[34]>\s*<p[^>]*>(.*?)</p>#si', $faq_block, $items, PREG_SET_ORDER ) ) {
			foreach ( $items as $it ) {
				$q = trim( wp_strip_all_tags( $it[1] ) );
				$a = trim( wp_strip_all_tags( $it[2] ) );
				if ( strlen( $q ) > 8 && strlen( $a ) > 20 ) {
					$faqs[] = array( 'question' => $q, 'answer' => $a );
				}
			}
		}
	}

	// 3. Check for .faq-item blocks
	if ( empty( $faqs ) && preg_match_all( '#<div[^>]*class=["\'][^"\']*faq-item[^"\']*["\'][^>]*>.*?<h[34][^>]*>(.*?)</h[34]>.*?<p[^>]*>(.*?)</p>.*?</div>#si', $content, $divs, PREG_SET_ORDER ) ) {
		foreach ( $divs as $d ) {
			$q = trim( wp_strip_all_tags( $d[1] ) );
			$a = trim( wp_strip_all_tags( $d[2] ) );
			if ( strlen( $q ) > 8 && strlen( $a ) > 20 ) {
				$faqs[] = array( 'question' => $q, 'answer' => $a );
			}
		}
	}

	// Only return if at least 2 genuine questions found (single isolated question is not an FAQ page)
	return count( $faqs ) >= 2 ? $faqs : array();
}

/**
 * Generate canonical Organization schema node.
 *
 * @return array
 */
function ipob_schema_organization_node() {
	$base = untrailingslashit( home_url() );
	return array(
		'@type'                    => array( 'NewsMediaOrganization', 'Organization' ),
		'@id'                      => "{$base}/#organization",
		'name'                     => 'IPO Bulletin',
		'legalName'                => 'IPO Bulletin',
		'alternateName'            => array( 'IPOBulletin', 'ipobulletin.com', 'IPO Bulletin India' ),
		'url'                      => "{$base}/",
		'description'              => "India's independent IPO news and primary market equity research desk — tracking live IPO GMP today, upcoming Mainboard and SME IPO calendars, QIB/NII/Retail subscription status, Link Intime and KFintech allotment portals, and NSE/BSE listing gains.",
		'logo'                     => array(
			'@type'      => 'ImageObject',
			'@id'        => "{$base}/#logo",
			'url'        => "{$base}/wp-content/themes/ipobulletin-v4/assets/logo-icon.png",
			'contentUrl' => "{$base}/wp-content/themes/ipobulletin-v4/assets/logo-icon.png",
			'caption'    => 'IPO Bulletin',
		),
		'sameAs'                   => array(
			'https://x.com/ipobulletin',
			'https://news.google.com/publications/ipobulletin',
		),
		'publishingPrinciples'     => "{$base}/about-us/",
		'correctionsPolicy'        => "{$base}/contact-us/",
		'ethicsPolicy'             => "{$base}/disclaimer/",
		'actionableFeedbackPolicy' => "{$base}/contact-us/",
	);
}

/**
 * Generate canonical WebSite schema node.
 *
 * @return array
 */
function ipob_schema_website_node() {
	$base = untrailingslashit( home_url() );
	return array(
		'@type'       => 'WebSite',
		'@id'         => "{$base}/#website",
		'url'         => "{$base}/",
		'name'        => 'IPO Bulletin',
		'inLanguage'  => 'en-IN',
		'description' => 'Track live IPO GMP today, upcoming Mainboard & SME IPO calendar, subscription status, and allotment results.',
		'publisher'   => array( '@id' => "{$base}/#organization" ),
		'potentialAction' => array(
			'@type'       => 'SearchAction',
			'target'      => "{$base}/?s={search_term_string}",
			'query-input' => 'required name=search_term_string',
		),
	);
}

/**
 * Build schema graph for a single post.
 *
 * @param WP_Post|null $post WordPress post object.
 * @return array
 */
function ipob_schema_build_post_graph( $post = null ) {
	if ( ! $post ) {
		$post = get_post();
	}
	if ( ! $post || 'post' !== $post->post_type ) {
		return array();
	}

	$base      = untrailingslashit( home_url() );
	$permalink = get_permalink( $post );
	$title     = html_entity_decode( get_the_title( $post ), ENT_QUOTES | ENT_HTML5, 'UTF-8' );

	// Determine Article vs NewsArticle type
	$categories   = get_the_category( $post->ID );
	$cat_slugs    = ! empty( $categories ) ? wp_list_pluck( $categories, 'slug' ) : array();
	$article_type = in_array( 'ipo-guides', $cat_slugs, true ) || in_array( 'guides', $cat_slugs, true ) ? 'Article' : 'NewsArticle';

	// Clean description
	$raw_excerpt = ! empty( $post->post_excerpt ) ? $post->post_excerpt : wp_trim_words( wp_strip_all_tags( $post->post_content ), 35, '...' );
	$description = html_entity_decode( $raw_excerpt, ENT_QUOTES | ENT_HTML5, 'UTF-8' );

	// Featured image
	$thumb_id  = get_post_thumbnail_id( $post );
	$image_url = $thumb_id ? wp_get_attachment_image_url( $thumb_id, 'full' ) : "{$base}/wp-content/themes/ipobulletin-v4/assets/logo-icon.png";

	// Breadcrumb List
	$crumbs = array(
		array( 'Home', "{$base}/" ),
	);
	$primary_cat = ! empty( $categories ) ? $categories[0] : null;
	if ( $primary_cat ) {
		$cat_link = get_category_link( $primary_cat->term_id );
		$crumbs[] = array( $primary_cat->name, $cat_link );
	}
	$crumbs[] = array( $title, $permalink );

	$breadcrumb_elements = array();
	foreach ( $crumbs as $idx => $c ) {
		$breadcrumb_elements[] = array(
			'@type'    => 'ListItem',
			'position' => $idx + 1,
			'name'     => $c[0],
			'item'     => $c[1],
		);
	}

	$graph = array(
		ipob_schema_organization_node(),
		ipob_schema_website_node(),
		array(
			'@type'         => 'WebPage',
			'@id'           => "{$permalink}#webpage",
			'url'           => $permalink,
			'name'          => $title,
			'description'   => $description,
			'inLanguage'    => 'en-IN',
			'isPartOf'      => array( '@id' => "{$base}/#website" ),
			'breadcrumb'    => array( '@id' => "{$permalink}#breadcrumb" ),
			'datePublished' => get_the_date( 'c', $post ),
			'dateModified'  => get_the_modified_date( 'c', $post ),
		),
		array(
			'@type'           => 'BreadcrumbList',
			'@id'             => "{$permalink}#breadcrumb",
			'itemListElement' => $breadcrumb_elements,
		),
		array(
			'@type'            => $article_type,
			'@id'              => "{$permalink}#article",
			'isPartOf'         => array( '@id' => "{$permalink}#webpage" ),
			'headline'         => $title,
			'description'      => $description,
			'mainEntityOfPage' => $permalink,
			'datePublished'    => get_the_date( 'c', $post ),
			'dateModified'     => get_the_modified_date( 'c', $post ),
			'inLanguage'       => 'en-IN',
			'publisher'        => array( '@id' => "{$base}/#organization" ),
			'author'           => array(
				'@type'    => 'Person',
				'name'     => get_the_author_meta( 'display_name', $post->post_author ) ?: 'Rajesh Verma',
				'jobTitle' => 'Lead Financial Researcher & Editor',
				'url'      => "{$base}/about-us/",
			),
			'image'            => array(
				'@type' => 'ImageObject',
				'url'   => $image_url,
			),
		),
	);

	// Conditional FAQPage schema: only if real visible FAQ items exist in content
	$visible_faqs = ipob_schema_extract_visible_faqs( $post->post_content );
	if ( ! empty( $visible_faqs ) ) {
		$faq_items = array();
		foreach ( $visible_faqs as $faq ) {
			$faq_items[] = array(
				'@type'          => 'Question',
				'name'           => $faq['question'],
				'acceptedAnswer' => array(
					'@type' => 'Answer',
					'text'  => $faq['answer'],
				),
			);
		}
		$graph[] = array(
			'@type'      => 'FAQPage',
			'@id'        => "{$permalink}#faq",
			'mainEntity' => $faq_items,
		);
	}

	return $graph;
}

/**
 * Filter AIOSEO schema output to integrate cleanly without duplicates.
 */
add_filter( 'aioseo_schema_output', function ( $graphs ) {
	if ( ! is_singular( 'post' ) || ! is_array( $graphs ) ) {
		return $graphs;
	}

	$post = get_post();
	if ( ! $post ) {
		return $graphs;
	}

	// 1. Upgrade generic Article to NewsArticle if appropriate
	$categories = get_the_category( $post->ID );
	$cat_slugs  = ! empty( $categories ) ? wp_list_pluck( $categories, 'slug' ) : array();
	$is_guide   = in_array( 'ipo-guides', $cat_slugs, true ) || in_array( 'guides', $cat_slugs, true );

	foreach ( $graphs as &$node ) {
		if ( ! is_array( $node ) ) {
			continue;
		}
		$type = $node['@type'] ?? '';
		if ( in_array( $type, array( 'Article', 'BlogPosting', 'NewsArticle' ), true ) ) {
			$node['@type'] = $is_guide ? 'Article' : 'NewsArticle';
			// Ensure datePublished and dateModified are set
			if ( empty( $node['datePublished'] ) ) {
				$node['datePublished'] = get_the_date( 'c', $post );
			}
			if ( empty( $node['dateModified'] ) ) {
				$node['dateModified'] = get_the_modified_date( 'c', $post );
			}
		}
	}
	unset( $node );

	// 2. Add visible FAQPage to AIOSEO graph if visible FAQs exist and not already in graph
	$has_faq_node = false;
	foreach ( $graphs as $node ) {
		if ( is_array( $node ) && ( $node['@type'] ?? '' ) === 'FAQPage' ) {
			$has_faq_node = true;
			break;
		}
	}

	if ( ! $has_faq_node ) {
		$visible_faqs = ipob_schema_extract_visible_faqs( $post->post_content );
		if ( ! empty( $visible_faqs ) ) {
			$faq_items = array();
			foreach ( $visible_faqs as $faq ) {
				$faq_items[] = array(
					'@type'          => 'Question',
					'name'           => $faq['question'],
					'acceptedAnswer' => array(
						'@type' => 'Answer',
						'text'  => $faq['answer'],
					),
				);
			}
			$permalink = get_permalink( $post );
			$graphs[]  = array(
				'@type'      => 'FAQPage',
				'@id'        => "{$permalink}#faq",
				'mainEntity' => $faq_items,
			);
		}
	}

	return $graphs;
}, 30 );

/**
 * Output JSON-LD schema in wp_head on singular posts when AIOSEO is NOT active.
 */
add_action( 'wp_head', function () {
	// If AIOSEO or another SEO plugin is handling schema, skip duplicate standalone emission
	if ( ipob_schema_has_aioseo() ) {
		return;
	}

	if ( ! is_singular( 'post' ) ) {
		return;
	}

	$graph = ipob_schema_build_post_graph();
	if ( empty( $graph ) ) {
		return;
	}

	$payload = array(
		'@context' => 'https://schema.org',
		'@graph'   => $graph,
	);

	echo "\n<!-- IPO Bulletin Structured Data (Schema.org) -->\n";
	echo '<script type="application/ld+json">' . wp_json_encode( $payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT ) . "</script>\n";
}, 25 );

/**
 * Clean legacy embedded <script type="application/ld+json"> from post body content.
 * Prevents conflicting duplicate schemas from previously merged posts.
 */
add_filter( 'the_content', function ( $content ) {
	if ( ! is_string( $content ) || false === strpos( $content, 'application/ld+json' ) ) {
		return $content;
	}
	// Strip hardcoded schema scripts embedded in post body
	$out = preg_replace( '#<script[^>]*type=["\']application/ld\+json["\'][^>]*>.*?</script>#si', '', $content );
	return ( null === $out ) ? $content : $out;
}, 1 );
