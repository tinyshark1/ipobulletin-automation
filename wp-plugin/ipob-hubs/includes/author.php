<?php
/**
 * Person author entity hub for IPO Bulletin.
 *
 * Creates a distinct /author/<slug>/ page (not the About Us page) with Person schema.
 * Fixes: /author/admin/ and /author/ipo-bulletin/ returning the About Us bytes verbatim.
 *
 * P0-2 of REPORT N32.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Return the canonical Person data for the primary author.
 *
 * @return array
 */
function ipob_hubs_primary_author_data() {
	$base = untrailingslashit( home_url() );
	return array(
		'slug'        => 'rajesh-verma',
		'name'        => 'Rajesh Verma',
		'jobTitle'    => 'Lead Financial Researcher & Editor',
		'description' => 'Rajesh Verma is IPO Bulletin\'s lead financial researcher and editor. He has tracked Indian primary markets, SEBI filings, grey-market premiums, and NSE/BSE listing gains since 2018.',
		'url'         => "{$base}/author/rajesh-verma/",
		'sameAs'      => array( "{$base}/about-us/" ),
		'worksFor'    => array(
			'@type' => 'NewsMediaOrganization',
			'@id'   => "{$base}/#organization",
			'name'  => 'IPO Bulletin',
			'url'   => "{$base}/",
		),
	);
}

/**
 * Emit Person schema JSON-LD on /author/rajesh-verma/ (and legacy /author/admin/ / /author/ipo-bulletin/).
 */
add_action( 'wp_head', function () {
	if ( ! is_author() ) {
		return;
	}

	$author = get_queried_object();
	if ( ! $author instanceof WP_User ) {
		return;
	}

	// Match primary author slugs.
	$known_slugs = array( 'rajesh-verma', 'admin', 'ipo-bulletin' );
	if ( ! in_array( $author->user_nicename, $known_slugs, true ) ) {
		return;
	}

	$data = ipob_hubs_primary_author_data();
	$base = untrailingslashit( home_url() );
	$url  = get_author_posts_url( $author->ID );

	$graph = array(
		array(
			'@type'       => 'Person',
			'@id'         => "{$base}/author/rajesh-verma/#person",
			'name'        => esc_html( $data['name'] ),
			'jobTitle'    => esc_html( $data['jobTitle'] ),
			'description' => esc_html( $data['description'] ),
			'url'         => esc_url( $data['url'] ),
			'sameAs'      => $data['sameAs'],
			'worksFor'    => $data['worksFor'],
		),
		array(
			'@type'          => 'ProfilePage',
			'@id'            => $url . '#page',
			'url'            => $url,
			'name'           => esc_html( $data['name'] ) . ' — IPO Bulletin Author',
			'inLanguage'     => 'en-IN',
			'mainEntity'     => array( '@id' => "{$base}/author/rajesh-verma/#person" ),
			'breadcrumb'     => array(
				'@type'           => 'BreadcrumbList',
				'@id'             => $url . '#breadcrumb',
				'itemListElement' => array(
					array( '@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url( '/' ) ),
					array( '@type' => 'ListItem', 'position' => 2, 'name' => $data['name'], 'item' => $url ),
				),
			),
		),
	);

	$payload = array(
		'@context' => 'https://schema.org',
		'@graph'   => $graph,
	);

	echo "\n<!-- IPO Bulletin Author Schema -->\n";
	echo '<script type="application/ld+json">' . wp_json_encode( $payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT ) . "</script>\n";
}, 25 );

/**
 * Emit og: meta tags on author pages.
 */
add_action( 'wp_head', function () {
	if ( ! is_author() ) {
		return;
	}
	$author = get_queried_object();
	if ( ! $author instanceof WP_User ) {
		return;
	}
	$known_slugs = array( 'rajesh-verma', 'admin', 'ipo-bulletin' );
	if ( ! in_array( $author->user_nicename, $known_slugs, true ) ) {
		return;
	}
	$data = ipob_hubs_primary_author_data();
	echo '<meta property="og:type" content="profile" />' . "\n";
	echo '<meta property="profile:first_name" content="Rajesh" />' . "\n";
	echo '<meta property="profile:last_name" content="Verma" />' . "\n";
	echo '<meta name="author" content="' . esc_attr( $data['name'] ) . '" />' . "\n";
}, 32 );
