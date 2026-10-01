<?php
/**
 * Thin-page guard (noindex,follow), document titles and JSON-LD (CollectionPage + ItemList + BreadcrumbList,
 * publisher Organization "Team IPO Bulletin") for hub and archive pages.
 */

defined( 'ABSPATH' ) || exit;

/** View model for the current request, computed once. */
function ipob_hubs_current_view() {
	static $view = false;
	if ( false !== $view ) {
		return $view;
	}
	$view = null;
	if ( is_tax( 'ipob_ipo' ) ) {
		$view = array( 'type' => 'ipo' ) + ipob_hubs_ipo_view( get_queried_object() );
	} elseif ( is_tax( array( 'ipob_stock', 'ipob_index' ) ) ) {
		$view = array( 'type' => 'simple' ) + ipob_hubs_simple_view( get_queried_object() );
	} elseif ( get_query_var( 'ipob_hub_archive' ) ) {
		$filters = ipob_hubs_archive_filters();
		$view    = array(
			'type'    => 'archive',
			'filters' => $filters,
			'items'   => ipob_hubs_archive_items( $filters ),
			'title'   => ipob_hubs_archive_title( $filters ),
		);
	}
	return $view;
}

add_filter( 'wp_robots', function ( $robots ) {
	$view = ipob_hubs_current_view();
	if ( $view && 'archive' !== $view['type'] && empty( $view['indexable'] ) ) {
		unset( $robots['index'], $robots['max-image-preview'] );
		$robots['noindex'] = true;
		$robots['follow']  = true;
	}
	return $robots;
}, 20 );

add_filter( 'document_title_parts', function ( $parts ) {
	$view = ipob_hubs_current_view();
	if ( ! $view ) {
		return $parts;
	}
	if ( 'ipo' === $view['type'] ) {
		$parts['title'] = $view['name'] . ': Dates, Price Band, Subscription & News';
	} elseif ( 'simple' === $view['type'] ) {
		$parts['title'] = $view['name'] . ': Latest News & Analysis';
	} else {
		// /ipo/ archive views run on index.php, so WordPress (and SEO plugins) treat them as the front page and
		// would add the site tagline: replace the whole title.
		$parts = array( 'title' => $view['title'], 'site' => get_bloginfo( 'name', 'display' ) );
	}
	return $parts;
} );

// ---- archive views: full document title, meta description and canonical, also when an SEO plugin (AIOSEO) is
// active, which otherwise prints the site's home title / description / canonical on these index.php views.
function ipob_hubs_archive_view() {
	$view = ipob_hubs_current_view();
	return $view && 'archive' === $view['type'] ? $view : null;
}

function ipob_hubs_archive_document_title( $view ) {
	$sep = apply_filters( 'document_title_separator', '-' );
	return $view['title'] . ' ' . $sep . ' ' . get_bloginfo( 'name', 'display' );
}

function ipob_hubs_archive_description( $view ) {
	$n = count( $view['items'] );
	if ( ! $n ) {
		return $view['title'] . ' on ' . get_bloginfo( 'name', 'display' ) . ': dates, price bands, subscription and listing news as soon as issues are announced.';
	}
	return sprintf(
		'%1$s: %2$d %3$s tracked by %4$s, with dates, price bands, subscription status and listing news for each.',
		$view['title'],
		$n,
		1 === $n ? 'issue' : 'issues',
		get_bloginfo( 'name', 'display' )
	);
}

/** One URL per filter combination: /ipo/sme/ and /ipo/2026/ for single filters, else /ipo/?board=&year=&status=. */
function ipob_hubs_archive_canonical( $filters ) {
	$set = array_filter( $filters );
	if ( 1 === count( $set ) && ! empty( $set['board'] ) ) {
		return home_url( '/ipo/' . $set['board'] . '/' );
	}
	if ( 1 === count( $set ) && ! empty( $set['year'] ) ) {
		return home_url( '/ipo/' . $set['year'] . '/' );
	}
	$url = home_url( '/ipo/' );
	return $set ? add_query_arg( array_map( 'rawurlencode', $set ), $url ) : $url;
}

function ipob_hubs_seo_plugin_active() {
	return function_exists( 'aioseo' ) || defined( 'WPSEO_VERSION' ) || defined( 'RANK_MATH_VERSION' );
}

$ipob_hubs_archive_title = function ( $title ) {
	$view = ipob_hubs_archive_view();
	return $view ? ipob_hubs_archive_document_title( $view ) : $title;
};
add_filter( 'pre_get_document_title', $ipob_hubs_archive_title, PHP_INT_MAX );
add_filter( 'aioseo_title', $ipob_hubs_archive_title, PHP_INT_MAX );
add_filter( 'wp_title', function ( $title ) {
	$view = ipob_hubs_archive_view();
	return $view ? ipob_hubs_archive_document_title( $view ) : $title;
}, PHP_INT_MAX );

add_filter( 'aioseo_description', function ( $description ) {
	$view = ipob_hubs_archive_view();
	return $view ? ipob_hubs_archive_description( $view ) : $description;
}, PHP_INT_MAX );

add_filter( 'aioseo_canonical_url', function ( $url ) {
	$view = ipob_hubs_archive_view();
	return $view ? ipob_hubs_archive_canonical( $view['filters'] ) : $url;
}, PHP_INT_MAX );

/** AIOSEO Open Graph / Twitter tags: the same title, description and URL as the page. */
$ipob_hubs_archive_social = function ( $tags ) {
	$view = ipob_hubs_archive_view();
	if ( ! $view || ! is_array( $tags ) ) {
		return $tags;
	}
	$title = ipob_hubs_archive_document_title( $view );
	$desc  = ipob_hubs_archive_description( $view );
	$canonical = ipob_hubs_archive_canonical( $view['filters'] );
	foreach ( array( 'og:title' => $title, 'twitter:title' => $title, 'og:description' => $desc, 'twitter:description' => $desc, 'og:url' => $canonical ) as $k => $v ) {
		if ( array_key_exists( $k, $tags ) ) {
			$tags[ $k ] = $v;
		}
	}
	return $tags;
};
add_filter( 'aioseo_facebook_tags', $ipob_hubs_archive_social, PHP_INT_MAX );
add_filter( 'aioseo_twitter_tags', $ipob_hubs_archive_social, PHP_INT_MAX );

// Without an SEO plugin WordPress prints neither a description nor a canonical on these views: add both.
add_action( 'wp_head', function () {
	$view = ipob_hubs_archive_view();
	if ( ! $view || ipob_hubs_seo_plugin_active() ) {
		return;
	}
	echo '<meta name="description" content="' . esc_attr( ipob_hubs_archive_description( $view ) ) . "\" />\n";
	echo '<link rel="canonical" href="' . esc_url( ipob_hubs_archive_canonical( $view['filters'] ) ) . "\" />\n";
}, 2 );

function ipob_hubs_publisher() {
	return array(
		'@type' => 'Organization',
		'name'  => 'Team IPO Bulletin',
		'url'   => home_url( '/' ),
	);
}

function ipob_hubs_schema( $view, $url ) {
	$name   = 'archive' === $view['type'] ? $view['title'] : $view['name'];
	$crumbs = array( array( 'Home', home_url( '/' ) ) );
	if ( 'ipo' === $view['type'] || 'archive' === $view['type'] ) {
		$crumbs[] = array( 'IPOs', home_url( '/ipo/' ) );
	} elseif ( 'ipob_stock' === $view['term']->taxonomy ) {
		$crumbs[] = array( 'Stocks', home_url( '/stock/' ) );
	} else {
		$crumbs[] = array( 'Indices', home_url( '/index/' ) );
	}
	if ( 'archive' !== $view['type'] || $url !== home_url( '/ipo/' ) ) {
		$crumbs[] = array( $name, $url );
	}

	$list = array();
	if ( 'archive' === $view['type'] ) {
		foreach ( array_slice( $view['items'], 0, 100 ) as $i => $it ) {
			$list[] = array( '@type' => 'ListItem', 'position' => $i + 1, 'url' => $it['url'], 'name' => $it['name'] );
		}
	} else {
		foreach ( array_slice( array_reverse( $view['posts'] ), 0, 100 ) as $i => $p ) {
			$list[] = array( '@type' => 'ListItem', 'position' => $i + 1, 'url' => get_permalink( $p ), 'name' => get_the_title( $p ) );
		}
	}

	return array(
		'@context' => 'https://schema.org',
		'@graph'   => array(
			array(
				'@type'      => 'CollectionPage',
				'@id'        => $url . '#page',
				'url'        => $url,
				'name'       => $name,
				'inLanguage' => 'en-IN',
				'isPartOf'   => array( '@type' => 'WebSite', 'url' => home_url( '/' ), 'name' => get_bloginfo( 'name' ) ),
				'publisher'  => ipob_hubs_publisher(),
				'breadcrumb' => array( '@id' => $url . '#breadcrumb' ),
				'mainEntity' => array( '@type' => 'ItemList', 'numberOfItems' => count( $list ), 'itemListElement' => $list ),
			),
			array(
				'@type'           => 'BreadcrumbList',
				'@id'             => $url . '#breadcrumb',
				'itemListElement' => array_map(
					function ( $c, $i ) {
						return array( '@type' => 'ListItem', 'position' => $i + 1, 'name' => $c[0], 'item' => $c[1] );
					},
					$crumbs,
					array_keys( $crumbs )
				),
			),
		),
	);
}

add_action( 'wp_head', function () {
	$view = ipob_hubs_current_view();
	if ( ! $view ) {
		return;
	}
	$url = 'archive' === $view['type'] ? ipob_hubs_archive_canonical( $view['filters'] ) : get_term_link( $view['term'] );
	if ( is_wp_error( $url ) ) {
		return;
	}
	echo '<script type="application/ld+json">' . wp_json_encode( ipob_hubs_schema( $view, $url ), JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . "</script>\n";
}, 30 );
