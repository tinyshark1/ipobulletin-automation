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
		unset( $robots['index'], $robots['max-image-preview'], $robots['max-snippet'], $robots['max-video-preview'] );
		$robots['noindex'] = true;
		$robots['follow']  = true;
		return $robots;
	}
	if ( empty( $robots['noindex'] ) ) {
		$robots['index']             = true;
		$robots['follow']            = true;
		$robots['max-image-preview'] = 'large';
		$robots['max-snippet']       = '-1';
		$robots['max-video-preview'] = '-1';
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

// ---- Sitemap cleanup (1.3.1): exclude noindex hub terms and 301-redirected legacy slugs from XML sitemaps.
const IPOB_HUBS_REDIRECTED_PAGE_SLUGS = array(
	'financial-results',
	'global-indices',
	'cryptocurrencies',
	'listing-performance',
);

const IPOB_HUBS_REDIRECTED_CATEGORY_SLUGS = array(
	'gmp-update',
);

function ipob_hubs_is_term_indexable( $term ) {
	if ( ! ( $term instanceof WP_Term ) ) {
		return true;
	}
	if ( 'ipob_ipo' === $term->taxonomy ) {
		$v = ipob_hubs_ipo_view( $term );
		return ! empty( $v['indexable'] );
	}
	if ( in_array( $term->taxonomy, array( 'ipob_stock', 'ipob_index' ), true ) ) {
		$v = ipob_hubs_simple_view( $term );
		return ! empty( $v['indexable'] );
	}
	if ( 'category' === $term->taxonomy && in_array( $term->slug, IPOB_HUBS_REDIRECTED_CATEGORY_SLUGS, true ) ) {
		return false;
	}
	return true;
}

add_filter( 'aioseo_sitemap_terms', function ( $terms ) {
	if ( ! is_array( $terms ) ) {
		return $terms;
	}
	return array_values(
		array_filter(
			$terms,
			function ( $entry ) {
				$term_id = is_object( $entry ) ? ( $entry->term_id ?? 0 ) : ( is_array( $entry ) ? ( $entry['term_id'] ?? 0 ) : 0 );
				if ( ! $term_id ) {
					return true;
				}
				$term = get_term( (int) $term_id );
				if ( ! $term || is_wp_error( $term ) ) {
					return true;
				}
				return ipob_hubs_is_term_indexable( $term );
			}
		)
	);
}, 20 );

add_filter( 'aioseo_sitemap_posts', function ( $posts ) {
	if ( ! is_array( $posts ) ) {
		return $posts;
	}
	return array_values(
		array_filter(
			$posts,
			function ( $entry ) {
				$slug = is_object( $entry ) ? ( $entry->post_name ?? '' ) : ( is_array( $entry ) ? ( $entry['post_name'] ?? '' ) : '' );
				return ! in_array( (string) $slug, IPOB_HUBS_REDIRECTED_PAGE_SLUGS, true );
			}
		)
	);
}, 20 );

// ---- Front-page SEO & Schema Deduplication (1.3.1, zero theme edits):
// 1. Replace generic front-page slogan H1 with keyword-anchored primary market H1.
// 2. Remove duplicate front-page Organization/WebSite JSON-LD and spurious front-page BreadcrumbList from AIOSEO schema.
add_filter( 'aioseo_schema_output', function ( $graphs ) {
	if ( ! is_front_page() || ipob_hubs_current_view() || ! is_array( $graphs ) ) {
		return $graphs;
	}
	return array_values(
		array_filter(
			$graphs,
			function ( $node ) {
				$type = is_array( $node ) ? ( $node['@type'] ?? '' ) : '';
				return 'BreadcrumbList' !== $type;
			}
		)
	);
}, 20 );

add_action( 'template_redirect', function () {
	if ( is_admin() || ! is_front_page() || ipob_hubs_current_view() || ! empty( $_COOKIE['fake_aioseo'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
		return;
	}
	ob_start( function ( $html ) {
		// 1. Upgrade generic slogan H1 on the homepage to descriptive SEO H1.
		$html = preg_replace(
			'#<h1([^>]*)>\s*Every IPO move,\s*tracked the moment it happens\.\s*</h1>#i',
			'<h1$1>IPO Bulletin: Live Indian IPO News, Grey Market Premium (GMP), Subscription &amp; Allotment Status</h1>',
			$html,
			1
		);
		// 2. If both the theme and AIOSEO emitted WebSite/Organization JSON-LD blocks, strip the duplicate theme block.
		if ( false !== strpos( $html, 'class="aioseo-schema"' ) ) {
			$html = preg_replace_callback(
				'#<script\s+type=["\']application/ld\+json["\']\s*>\s*(\{.*?\})\s*</script>#s',
				function ( $m ) {
					if ( false !== strpos( $m[1], 'assets/logo-icon.png' ) && false !== strpos( $m[1], '"@type"' ) ) {
						return '';
					}
					return $m[0];
				},
				$html,
				1
			);
		}
		return $html;
	} );
}, 1 );

// ---- Core Web Vitals (1.3.1): fetchpriority="high" + decoding="async" on singular post hero image.
add_filter( 'wp_get_attachment_image_attributes', function ( $attr ) {
	static $hero_done = false;
	if ( is_singular( 'post' ) && ! $hero_done ) {
		$hero_done             = true;
		$attr['fetchpriority'] = 'high';
		$attr['decoding']      = 'async';
		unset( $attr['loading'] );
	} else {
		if ( empty( $attr['loading'] ) ) {
			$attr['loading'] = 'lazy';
		}
		$attr['decoding'] = 'async';
	}
	return $attr;
}, 20 );

// ---- Open IPOs Automated Page Content Injection (1.3.2, zero theme edits):
// The theme's page-open-ipos.php template does not call the_content() and renders an empty notice when no IPO
// has status=open in its snapshot. Inject the automated post_content synced by research/ipo_calendar_updater.py
// (Open IPOs + Opening Next + Coming Months Pipeline) directly inside the main feed container.
add_action( 'template_redirect', function () {
	if ( is_admin() || ! is_page( 'open-ipos' ) ) {
		return;
	}
	$page_id = get_queried_object_id();
	$content = $page_id ? trim( (string) get_post_field( 'post_content', $page_id ) ) : '';
	if ( '' === $content ) {
		return;
	}
	ob_start( function ( $html ) use ( $content ) {
		$injected = '<div class="entry-content ipob-open-ipos-auto">' . $content . '</div>';
		$count    = 0;
		$replaced = preg_replace(
			'#(<div\s+class=["\']section-head["\']>\s*<h1>Open IPOs</h1>\s*<span\s+class=["\']meta["\']>)(.*?)(</span>\s*</div>)(.*?)(</(?:section|main)>)#is',
			'$1Live open issues, confirmed upcoming schedule &amp; next-months IPO pipeline$3' . "\n\t\t" . $injected . "\n\t" . '$5',
			$html,
			1,
			$count
		);
		if ( $count > 0 && is_string( $replaced ) ) {
			return $replaced;
		}
		return str_replace(
			'<div class="watch-empty"><p>No IPOs are currently open for subscription.</p></div>',
			$injected,
			$html
		);
	} );
}, 1 );

// ---- Check Allotment Duplicate Heading Cleanup (1.3.2, zero theme edits):
// page-check-allotment.php prints its own <div class="section-head"><h1>Check IPO Allotment Status</h1>...</div>
// and then calls ipob_render_allotment_status_section() which outputs a second <div class="section-head"><h2>Check your IPO allotment status</h2>...</div>.
// Strip the redundant inner .section-head inside #allotment-status when rendered on /check-allotment/.
add_action( 'template_redirect', function () {
	if ( is_admin() || ! is_page( 'check-allotment' ) ) {
		return;
	}
	ob_start( function ( $html ) {
		return preg_replace(
			'#(<section\s+class=["\']allotment-section["\']\s+id=["\']allotment-status["\']>\s*)<div\s+class=["\']section-head["\']>\s*<h2>.*?</h2>\s*<span\s+class=["\']meta["\']>.*?</span>\s*</div>#is',
			'$1',
			$html,
			1
		);
	} );
}, 1 );

// ---- Sidebar 52-Week High / Low 'perChange' Key Normalization (1.3.2, zero theme edits):
// inc/stock-action.php ipob_get_52week_movers() stores the percentage change under 'change_pct',
// whereas sidebar.php reads $h['perChange'] and $l['perChange'], causing every row to render '0.00%'.
$ipob_hubs_normalize_52week_movers = function ( $data ) {
	if ( ! is_array( $data ) ) {
		return $data;
	}
	foreach ( array( 'near_high', 'near_low' ) as $bucket ) {
		if ( empty( $data[ $bucket ] ) || ! is_array( $data[ $bucket ] ) ) {
			continue;
		}
		foreach ( $data[ $bucket ] as $idx => $row ) {
			if ( ! is_array( $row ) ) {
				continue;
			}
			$pct = isset( $row['change_pct'] ) ? (float) $row['change_pct'] : 0.0;
			if ( 0.0 === $pct ) {
				$fallback_key = 'near_high' === $bucket ? 'pct_from_high' : 'pct_from_low';
				$pct          = isset( $row[ $fallback_key ] ) ? (float) $row[ $fallback_key ] : 0.0;
			}
			$data[ $bucket ][ $idx ]['perChange'] = $pct;
		}
	}
	return $data;
};
add_filter( 'transient_ipob_52week_movers', $ipob_hubs_normalize_52week_movers, 20 );
add_filter( 'transient_ipob_52week_movers_stale', $ipob_hubs_normalize_52week_movers, 20 );
add_filter( 'pre_set_transient_ipob_52week_movers', $ipob_hubs_normalize_52week_movers, 20 );
add_filter( 'pre_set_transient_ipob_52week_movers_stale', $ipob_hubs_normalize_52week_movers, 20 );

// ---- Page Breadcrumb Trail Completion & Footer Grievance Officer Restoration (1.3.2, zero theme edits):
// 1. page.php prints <p class="breadcrumb"><a href="...">Home</a></p> without the current page title.
// 2. If another plugin strips the 4th span (Grievance Officer) from .footer-contacts, restore it so the 4-column footer contact bar stays complete.
add_action( 'template_redirect', function () {
	if ( is_admin() ) {
		return;
	}
	$is_subpage = is_page() && ! is_front_page();
	$title      = $is_subpage ? trim( wp_strip_all_tags( get_the_title( get_queried_object_id() ) ) ) : '';
	ob_start( function ( $html ) use ( $is_subpage, $title ) {
		if ( $is_subpage && '' !== $title ) {
			$trail = ' <span class="ipob-crumb-sep" aria-hidden="true">/</span> <span class="ipob-crumb-current" aria-current="page">' . esc_html( $title ) . '</span></p>';
			$html  = preg_replace(
				'#(<p\s+class=["\']breadcrumb["\']>\s*<a\s+href=[^>]+>Home</a>)\s*</p>#i',
				'$1' . $trail,
				$html,
				1
			);
		}
		if ( false !== strpos( $html, 'class="footer-contacts"' ) && false === strpos( $html, 'mailto:grievance@ipobulletin.com' ) ) {
			$grievance_span = "\n      " . '<span><strong>Grievance Officer:</strong> <a href="mailto:grievance@ipobulletin.com" style="color: inherit; text-decoration: underline;">grievance@ipobulletin.com</a></span>' . "\n    </div>";
			$html           = preg_replace(
				'#(<div\s+class=["\']footer-contacts["\'][^>]*>.*?)\s*</div>#is',
				'$1' . $grievance_span,
				$html,
				1
			);
		}
		return $html;
	} );
}, 0 );




