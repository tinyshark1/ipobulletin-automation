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
		$parts['title'] = $view['title'];
	}
	return $parts;
} );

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
	$url = 'archive' === $view['type'] ? home_url( add_query_arg( array() ) ) : get_term_link( $view['term'] );
	if ( is_wp_error( $url ) ) {
		return;
	}
	echo '<script type="application/ld+json">' . wp_json_encode( ipob_hubs_schema( $view, $url ), JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . "</script>\n";
}, 30 );
