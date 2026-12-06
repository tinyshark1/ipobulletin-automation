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
	if ( 'ipo' === $view['type'] || 'simple' === $view['type'] ) {
		$parts = array( 'title' => ipob_hubs_view_document_title( $view ) );
	} else {
		// /ipo/ archive views run on index.php, so WordPress (and SEO plugins) treat them as the front page and
		// would add the site tagline: replace the whole title.
		$parts = array( 'title' => $view['title'], 'site' => get_bloginfo( 'name', 'display' ) );
	}
	return $parts;
} );

/** High-intent SEO Title & Meta Description map for the front page and core pillar hubs. */
function ipob_hubs_core_page_seo() {
	if ( ipob_hubs_current_view() ) {
		return null;
	}
	$year = gmdate( 'Y' );
	if ( is_front_page() ) {
		return array(
			'title'       => 'IPO GMP Today, Upcoming IPOs & Allotment | IPO Bulletin',
			'description' => "Track live IPO GMP today, upcoming Mainboard and SME IPO calendar {$year}, subscription status, registrar allotment check, and NSE/BSE listing gains.",
		);
	}

	if ( ! is_page() ) {
		return null;
	}
	$slug = get_post_field( 'post_name', get_queried_object_id() );
	$map  = array(
		'ipo-calendar'         => array(
			'title'       => "IPO Calendar {$year}: Issue & Listing Dates | IPO Bulletin",
			'description' => "Live Indian IPO Calendar {$year} for Mainboard and SME IPOs. Track confirmed open and close dates, price bands, lot sizes, and T+3 listing dates on NSE and BSE.",
		),
		'open-ipos'            => array(
			'title'       => 'Open IPOs Today: Live Bidding & Dates | IPO Bulletin',
			'description' => 'Live list of open Mainboard and SME IPOs in India accepting bids today. Real-time subscription status, price bands, lot size, and live GMP updates.',
		),
		'upcoming-ipos'        => array(
			'title'       => "Upcoming IPOs {$year}: Dates & Price Bands | IPO Bulletin",
			'description' => "Track upcoming Mainboard and SME IPOs in India for {$year}. Get issue dates, price bands, lot sizes, issue sizes, and SEBI DRHP/RHP draft prospectus filings.",
		),
		'gmp-updates'          => array(
			'title'       => 'IPO GMP Today: Grey Market Premium & Gains | IPO Bulletin',
			'description' => 'Check live IPO GMP today (Grey Market Premium) for all open and upcoming Mainboard and SME IPOs in India. Real-time trends, price bands, and listing gains.',
		),
		'listed-ipos'          => array(
			'title'       => 'Recently Listed IPOs: Listing Price & Gains | IPO Bulletin',
			'description' => 'Track recently listed Mainboard and SME IPOs on NSE and BSE. Compare issue price vs listing price, listing gains %, 52-week high/low, and live returns.',
		),
		'check-allotment'      => array(
			'title'       => 'Check IPO Allotment Status Online | IPO Bulletin',
			'description' => 'Check Mainboard and SME IPO allotment status online by PAN, Application Number, or DP Client ID on Link Intime, KFintech, Bigshare, BSE, and NSE.',
		),
		'indian-indices'       => array(
			'title'       => 'Live Indian Stock Market Indices Today | IPO Bulletin',
			'description' => 'Track live Indian stock market indices today including NIFTY 50, BSE SENSEX, Nifty Bank, and India VIX with real-time point and percentage changes.',
		),
		'gmp-tracker'          => array(
			'title'       => "Live IPO GMP Tracker {$year}: Premium Today | IPO Bulletin",
			'description' => 'Real-time IPO Grey Market Premium (GMP) tracker for active and upcoming Indian Mainboard and SME IPOs, showing issue price band, GMP in Rs, and listing gain %.',
		),
		'subscription-tracker' => array(
			'title'       => 'IPO Subscription Status Live: QIB & Retail | IPO Bulletin',
			'description' => 'Track live IPO subscription status today across Qualified Institutional Buyers (QIB), Non-Institutional Investors (NII), and Retail categories on NSE/BSE.',
		),
		'about-us'             => array(
			'title'       => "About Us: India's IPO Research Desk | IPO Bulletin",
			'description' => "Learn about IPO Bulletin (ipobulletin.com), India's independent platform for Mainboard & SME IPO news, SEBI DRHP/RHP analysis, live GMP, and equity research.",
		),
		'contact-us'           => array(
			'title'       => 'Contact Us: Editorial & Data Desk | IPO Bulletin',
			'description' => 'Contact the IPO Bulletin editorial, research, compliance, and grievance redressal desks for Mainboard & SME IPO data corrections and SEBI filing updates.',
		),
	);
	return isset( $map[ $slug ] ) ? $map[ $slug ] : null;
}

// ---- archive & hub views: full document title, meta description and canonical, also when an SEO plugin (AIOSEO) is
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

function ipob_hubs_clean_hub_name( $name ) {
	$clean = trim( preg_replace( '/\s+(IPO|Limited|Ltd\.?|Pvt\.?\s*Ltd\.?)\b/i', '', (string) $name ) );
	return $clean ?: $name;
}

function ipob_hubs_view_document_title( $view ) {
	if ( 'ipo' === $view['type'] ) {
		$clean = ipob_hubs_clean_hub_name( $view['name'] );
		$t     = $clean . ' IPO: GMP, Dates, Price Band';
		if ( mb_strlen( $t ) > 60 ) {
			$t = $clean . ' IPO: GMP & Dates';
		}
		if ( mb_strlen( $t ) > 60 ) {
			$t = rtrim( mb_substr( $clean, 0, 48 ), ' ,.-' ) . ' IPO: GMP';
		}
		return $t;
	}
	if ( 'simple' === $view['type'] ) {
		$clean = ipob_hubs_clean_hub_name( $view['name'] );
		$t     = $clean . ': Share Price & Updates';
		if ( mb_strlen( $t ) > 60 ) {
			$t = rtrim( mb_substr( $clean, 0, 42 ), ' ,.-' ) . ': Price & News';
		}
		return $t;
	}
	return ipob_hubs_archive_document_title( $view );
}

function ipob_hubs_view_description( $view ) {
	if ( 'ipo' === $view['type'] ) {
		return 'Track ' . $view['name'] . ' live Grey Market Premium (GMP) today, confirmed open & close dates, price band, minimum lot size, QIB/NII/Retail subscription status, allotment check, and NSE/BSE listing news on IPO Bulletin.';
	}
	if ( 'simple' === $view['type'] ) {
		return 'Latest ' . $view['name'] . ' share price updates, quarterly financial results, valuation multiples, NSE/BSE corporate filings, and equity research analysis on IPO Bulletin.';
	}
	return ipob_hubs_archive_description( $view );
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
	return defined( 'AIOSEO_VERSION' )
		|| class_exists( 'AIOSEO\\Plugin\\AIOSEO' )
		|| function_exists( 'aioseo' )
		|| defined( 'WPSEO_VERSION' )
		|| defined( 'RANK_MATH_VERSION' );
}

// Remove theme's built-in meta tags when an SEO plugin (AIOSEO / Yoast / Rank Math) is active
// to prevent duplicate meta descriptions, duplicate canonicals, and duplicate Open Graph tags.
add_action( 'init', function () {
	if ( ipob_hubs_seo_plugin_active() ) {
		remove_action( 'wp_head', 'ipob_head_meta', 1 );
	}
} );
add_action( 'wp', function () {
	if ( ipob_hubs_seo_plugin_active() ) {
		remove_action( 'wp_head', 'ipob_head_meta', 1 );
	}
} );

$ipob_hubs_override_title = function ( $title ) {
	$view = ipob_hubs_current_view();
	if ( $view ) {
		return ipob_hubs_view_document_title( $view );
	}
	if ( ( is_front_page() || is_home() ) && ipob_hubs_seo_plugin_active() ) {
		return $title;
	}
	$core = ipob_hubs_core_page_seo();
	return $core ? $core['title'] : $title;
};
add_filter( 'pre_get_document_title', $ipob_hubs_override_title, PHP_INT_MAX );
add_filter( 'aioseo_title', $ipob_hubs_override_title, PHP_INT_MAX );
add_filter( 'wp_title', $ipob_hubs_override_title, PHP_INT_MAX );

add_filter( 'aioseo_description', function ( $description ) {
	$view = ipob_hubs_current_view();
	if ( $view ) {
		return ipob_hubs_view_description( $view );
	}
	$core = ipob_hubs_core_page_seo();
	return $core ? $core['description'] : $description;
}, PHP_INT_MAX );

add_filter( 'aioseo_canonical_url', function ( $url ) {
	$view = ipob_hubs_archive_view();
	return $view ? ipob_hubs_archive_canonical( $view['filters'] ) : $url;
}, PHP_INT_MAX );

/** AIOSEO Open Graph / Twitter tags: the same title, description and URL as the page. */
$ipob_hubs_archive_social = function ( $tags ) {
	if ( ! is_array( $tags ) ) {
		$tags = array();
	}
	$default_img = home_url( '/wp-content/themes/ipobulletin-v4/assets/logo-icon.png' );
	$view = ipob_hubs_current_view();
	if ( $view ) {
		$title     = ipob_hubs_view_document_title( $view );
		$desc      = ipob_hubs_view_description( $view );
		$canonical = 'archive' === $view['type'] ? ipob_hubs_archive_canonical( $view['filters'] ) : get_term_link( $view['term'] );
		if ( ! is_wp_error( $canonical ) ) {
			$tags['og:title']            = $title;
			$tags['twitter:title']       = $title;
			$tags['og:description']      = $desc;
			$tags['twitter:description']  = $desc;
			$tags['og:url']              = $canonical;
			$tags['og:type']             = 'website';
			$tags['twitter:card']        = 'summary_large_image';
			if ( empty( $tags['og:image'] ) ) {
				$tags['og:image'] = $default_img;
			}
			if ( empty( $tags['twitter:image'] ) ) {
				$tags['twitter:image'] = $default_img;
			}
		}
		return $tags;
	}
	$core = ipob_hubs_core_page_seo();
	if ( $core ) {
		$tags['og:title']            = $core['title'];
		$tags['twitter:title']       = $core['title'];
		$tags['og:description']      = $core['description'];
		$tags['twitter:description']  = $core['description'];
		$tags['og:type']             = 'website';
		$tags['twitter:card']        = 'summary_large_image';
		if ( empty( $tags['og:image'] ) ) {
			$tags['og:image'] = $default_img;
			}
		if ( empty( $tags['twitter:image'] ) ) {
			$tags['twitter:image'] = $default_img;
		}
	}
	return $tags;
};
add_filter( 'aioseo_facebook_tags', $ipob_hubs_archive_social, PHP_INT_MAX );
add_filter( 'aioseo_twitter_tags', $ipob_hubs_archive_social, PHP_INT_MAX );

// Without an SEO plugin WordPress prints neither a description nor a canonical on these views: add both.
add_action( 'wp_head', function () {
	if ( ipob_hubs_seo_plugin_active() ) {
		return;
	}
	$view = ipob_hubs_current_view();
	if ( $view ) {
		$desc = ipob_hubs_view_description( $view );
		if ( '' !== $desc ) {
			echo '<meta name="description" content="' . esc_attr( $desc ) . "\" />\n";
		}
		if ( 'archive' === $view['type'] ) {
			echo '<link rel="canonical" href="' . esc_url( ipob_hubs_archive_canonical( $view['filters'] ) ) . "\" />\n";
		}
		return;
	}
	$core = ipob_hubs_core_page_seo();
	if ( $core ) {
		echo '<meta name="description" content="' . esc_attr( $core['description'] ) . "\" />\n";
	}
}, 2 );

function ipob_hubs_publisher() {
	return array(
		'@type' => 'Organization',
		'name'  => 'Team IPO Bulletin',
		'url'   => home_url( '/' ),
	);
}

/**
 * Canonical Person author node for IPO hub pages.
 *
 * @return array
 */
function ipob_hubs_author_node() {
	$base = untrailingslashit( home_url() );
	return array(
		'@type'       => 'Person',
		'@id'         => "{$base}/author/rajesh-verma/#person",
		'name'        => 'Rajesh Verma',
		'jobTitle'    => 'Lead Financial Researcher & Editor',
		'description' => 'Rajesh Verma is IPO Bulletin\'s lead financial researcher and editor, tracking Indian primary markets, SEBI filings, grey-market premiums and NSE/BSE listing gains since 2018.',
		'url'         => "{$base}/author/rajesh-verma/",
		'sameAs'      => array(
			"{$base}/about-us/",
		),
	);
}

/**
 * Build the JSON-LD @graph for the current hub/archive view.
 *
 * IPO detail pages (type=ipo): Article + FinancialProduct + BreadcrumbList.
 * Archive / stock / index pages: CollectionPage + ItemList + BreadcrumbList (unchanged).
 *
 * @param array  $view Computed view from ipob_hubs_current_view().
 * @param string $url  Canonical URL of the page.
 * @return array Full JSON-LD payload (includes @context).
 */
function ipob_hubs_schema( $view, $url ) {
	$name   = 'archive' === $view['type'] ? $view['title'] : $view['name'];
	$base   = untrailingslashit( home_url() );
	$crumbs = array( array( 'Home', home_url( '/' ) ) );
	if ( 'ipo' === $view['type'] || 'archive' === $view['type'] ) {
		$crumbs[] = array( 'IPOs', home_url( '/ipo/' ) );
	} elseif ( isset( $view['term'] ) && 'ipob_stock' === $view['term']->taxonomy ) {
		$crumbs[] = array( 'Stocks', home_url( '/stock/' ) );
	} else {
		$crumbs[] = array( 'Indices', home_url( '/index/' ) );
	}
	if ( 'archive' !== $view['type'] || $url !== home_url( '/ipo/' ) ) {
		$crumbs[] = array( $name, $url );
	}

	$breadcrumb_node = array(
		'@type'           => 'BreadcrumbList',
		'@id'             => $url . '#breadcrumb',
		'itemListElement' => array_map(
			function ( $c, $i ) {
				return array( '@type' => 'ListItem', 'position' => $i + 1, 'name' => $c[0], 'item' => $c[1] );
			},
			$crumbs,
			array_keys( $crumbs )
		),
	);

	// ---- IPO detail hub: emit Article + FinancialProduct ----
	if ( 'ipo' === $view['type'] ) {
		$graph = array( $breadcrumb_node );

		// Find the most-recent post tagged with this IPO term for dates.
		$posts    = $view['posts'] ?? array();
		$latest   = ! empty( $posts ) ? end( $posts ) : null;
		$pub_date = $latest ? get_the_date( 'c', $latest ) : gmdate( 'c' );
		$mod_date = $latest ? get_the_modified_date( 'c', $latest ) : gmdate( 'c' );

		// Use term's last-modified post date if available; fall back to term creation date.
		if ( ! $latest ) {
			$term_obj = $view['term'] ?? null;
			if ( $term_obj ) {
				$pub_date = gmdate( 'c', (int) get_term_meta( $term_obj->term_id, '_ipob_created', true ) ?: time() );
				$mod_date = $pub_date;
			}
		}

		$description = $view['intro'] ?? $view['name'] . ' IPO — issue dates, price band, lot size, GMP and subscription status on IPO Bulletin.';

		$graph[] = array(
			'@type' => 'Article',
			'@id'              => $url . '#article',
			'isPartOf'         => array( '@id' => $url . '#page' ),
			'headline'         => esc_html( $view['name'] ) . ': GMP Today, Issue Dates, Price Band, Lot Size, Subscription & Allotment Status',
			'description'      => esc_html( $description ),
			'mainEntityOfPage' => $url,
			'datePublished'    => $pub_date,
			'dateModified'     => $mod_date,
			'inLanguage'       => 'en-IN',
			'publisher'        => array( '@id' => "{$base}/#organization" ),
			'author'           => ipob_hubs_author_node(),
			'breadcrumb'       => array( '@id' => $url . '#breadcrumb' ),
		);

		// WebPage node so isPartOf resolves.
		$graph[] = array(
			'@type'      => 'WebPage',
			'@id'        => $url . '#page',
			'url'        => $url,
			'name'       => esc_html( $name ),
			'inLanguage' => 'en-IN',
			'isPartOf'   => array( '@type' => 'WebSite', 'url' => home_url( '/' ), 'name' => get_bloginfo( 'name' ) ),
		);

		// FinancialProduct node — only when real price/lot data is available.
		$b = $view['blocks'] ?? array();
		if ( isset( $b['price'] ) ) {
			$fp = array(
				'@type'       => 'FinancialProduct',
				'@id'         => $url . '#ipo-product',
				'name'        => esc_html( $view['name'] ),
				'description' => esc_html( $description ),
				'url'         => $url,
				'provider'    => array( '@id' => "{$base}/#organization" ),
			);
			if ( ! empty( $b['price']['price_low'] ) ) {
				$fp['offers'] = array(
					'@type'         => 'Offer',
					'priceCurrency' => 'INR',
					'lowPrice'      => (float) $b['price']['price_low'],
					'highPrice'     => (float) $b['price']['price_high'],
					'description'   => 'Price band per share',
				);
			}
			if ( ! empty( $b['price']['lot_size'] ) ) {
				$fp['additionalProperty'][] = array(
					'@type' => 'PropertyValue',
					'name'  => 'Lot Size',
					'value' => (int) $b['price']['lot_size'],
				);
			}
			// Issue dates as additionalProperty.
			$date_labels = array(
				'open_date'      => 'Opening Date',
				'close_date'     => 'Closing Date',
				'allotment_date' => 'Allotment Date',
				'listing_date'   => 'Listing Date',
			);
			foreach ( $date_labels as $key => $label ) {
				if ( ! empty( $view['dates'][ $key ] ) ) {
					$fp['additionalProperty'][] = array(
						'@type' => 'PropertyValue',
						'name'  => $label,
						'value' => esc_html( $view['dates'][ $key ] ),
					);
				}
			}
			if ( isset( $b['listing']['issue_price'] ) && $b['listing']['issue_price'] > 0 ) {
				$fp['additionalProperty'][] = array(
					'@type' => 'PropertyValue',
					'name'  => 'Issue Price',
					'value' => (float) $b['listing']['issue_price'],
				);
			}
			$graph[] = $fp;
		}

		return array(
			'@context' => 'https://schema.org',
			'@graph'   => $graph,
		);
	}

	// ---- Archive / stock / index hub: original CollectionPage + ItemList ----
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
			$breadcrumb_node,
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

// ---- P0-1: og:type=article + article:published_time / article:modified_time + meta name="author" for IPO hubs.
add_action( 'wp_head', function () {
	$view = ipob_hubs_current_view();
	if ( ! $view || 'ipo' !== $view['type'] ) {
		return;
	}
	// Find the most-recent post for dates.
	$posts    = $view['posts'] ?? array();
	$latest   = ! empty( $posts ) ? end( $posts ) : null;
	$pub_iso  = $latest ? get_the_date( 'c', $latest ) : gmdate( 'c' );
	$mod_iso  = $latest ? get_the_modified_date( 'c', $latest ) : gmdate( 'c' );

	echo '<meta property="og:type" content="article" />' . "\n";
	echo '<meta property="article:published_time" content="' . esc_attr( $pub_iso ) . '" />' . "\n";
	echo '<meta property="article:modified_time" content="' . esc_attr( $mod_iso ) . '" />' . "\n";
	echo '<meta name="author" content="Rajesh Verma" />' . "\n";
}, 31 );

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
	if ( ! is_object( $term ) ) {
		return true;
	}
	if ( 'ipob_term' === $term->taxonomy ) {
		return (int) $term->count > 0;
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

// ---- P1-3: Real lastmod dates for ipob_ipo and ipob_stock sitemaps.
// AIOSEO's wpSitemapIndexTerms / wpSitemapTerm filters let us inject lastmod per term.
add_filter( 'aioseo_sitemap_term', function ( $term_data, $term ) {
	if ( ! is_array( $term_data ) || ! ( $term instanceof WP_Term ) ) {
		return $term_data;
	}
	if ( ! in_array( $term->taxonomy, array( 'ipob_ipo', 'ipob_stock' ), true ) ) {
		return $term_data;
	}

	// Find the most recently modified post in this term.
	$q = new WP_Query(
		array(
			'post_type'           => 'post',
			'post_status'         => 'publish',
			'posts_per_page'      => 1,
			'orderby'             => 'modified',
			'order'               => 'DESC',
			'no_found_rows'       => true,
			'ignore_sticky_posts' => true,
			'tax_query'           => array(
				array(
					'taxonomy' => $term->taxonomy,
					'field'    => 'term_id',
					'terms'    => $term->term_id,
				),
			),
		)
	);

	if ( $q->have_posts() ) {
		$post = $q->posts[0];
		$lastmod = get_post_modified_time( 'c', true, $post );
		if ( $lastmod ) {
			$term_data['lastmod'] = $lastmod;
		}
	}

	// Raise priority for open/upcoming IPOs.
	if ( 'ipob_ipo' === $term->taxonomy ) {
		$meta_status = get_term_meta( $term->term_id, 'ipob_status', true );
		if ( in_array( $meta_status, array( 'open', 'upcoming' ), true ) ) {
			$term_data['priority'] = '0.9';
		}
	}

	return $term_data;
}, 10, 2 );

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

// ---- Front-page SEO, Brand Authority Entity & Indented Sitelinks Schema (1.3.3, zero theme edits):
// 1. Replace generic front-page slogan H1 with keyword-anchored primary market H1.
// 2. Emit canonical Brand Authority @graph (NewsMediaOrganization + WebSite with alternateName & SearchAction + SiteNavigationElement Sitelinks).
// 3. Remove duplicate front-page Organization/WebSite JSON-LD, duplicate <meta name="description">, and broken "not available" FAQ entries.
function ipob_hubs_brand_authority_schema() {
	$base      = untrailingslashit( home_url() );
	$year      = gmdate( 'Y' );
	$alt_names = array( 'IPOBulletin', 'ipobulletin.com', 'IPO Bulletin India', 'www.ipobulletin.com', 'the ipo bulletin' );
	$hubs      = array(
		array(
			'name'        => "Live IPO Calendar {$year}",
			'url'         => "{$base}/ipo-calendar/",
			'description' => 'Live Indian IPO Calendar for Mainboard and SME IPOs on NSE and BSE with open dates, close dates, price bands, lot size, and T+3 listing schedule.',
		),
		array(
			'name'        => 'Open & Upcoming IPOs',
			'url'         => "{$base}/open-ipos/",
			'description' => 'Currently open Mainboard and SME IPOs in India, IPOs opening next, live subscription status, price bands, and SEBI DRHP/RHP pipeline.',
		),
		array(
			'name'        => 'Live IPO GMP Today',
			'url'         => "{$base}/gmp-updates/",
			'description' => 'Daily IPO Grey Market Premium (GMP) today, upper price bands, and estimated listing gains for active and upcoming Mainboard and SME IPOs.',
		),
		array(
			'name'        => 'Check IPO Allotment Status',
			'url'         => "{$base}/check-allotment/",
			'description' => 'Check Mainboard and SME IPO allotment status online by PAN, Application Number, or DP ID on Link Intime (MUFG), KFintech, Bigshare, BSE, and NSE.',
		),
		array(
			'name'        => 'Recently Listed IPOs',
			'url'         => "{$base}/listed-ipos/",
			'description' => 'Track recently listed Mainboard and SME IPOs on NSE and BSE with issue price vs. listing open price, listing day gains %, and 52-week returns.',
		),
		array(
			'name'        => 'Live Indian Market Indices',
			'url'         => "{$base}/indian-indices/",
			'description' => 'Real-time Indian stock market indices including NIFTY 50, BSE SENSEX, Nifty Bank, Nifty IT, Midcap 100, Smallcap, and India VIX.',
		),
	);

	$nav_elements = array();
	$has_part     = array();
	foreach ( $hubs as $i => $h ) {
		$pos            = $i + 1;
		$id             = "{$base}/#sitelink-{$pos}";
		$nav_elements[] = array(
			'@type'       => 'SiteNavigationElement',
			'@id'         => $id,
			'position'    => $pos,
			'name'        => $h['name'],
			'description' => $h['description'],
			'url'         => $h['url'],
		);
		$has_part[]     = array( '@id' => $id );
	}

	return array(
		'@context' => 'https://schema.org',
		'@graph'   => array(
			array(
				'@type'                    => array( 'NewsMediaOrganization', 'Organization' ),
				'@id'                      => "{$base}/#organization",
				'name'                     => 'IPO Bulletin',
				'legalName'                => 'IPO Bulletin',
				'alternateName'            => $alt_names,
				'url'                      => "{$base}/",
				'description'              => "India's independent IPO news and primary market equity research desk — tracking live IPO GMP today, upcoming Mainboard and SME IPO calendars, QIB/NII/Retail subscription status, Link Intime and KFintech allotment portals, and NSE/BSE listing gains.",
				'logo'                     => array(
					'@type'      => 'ImageObject',
					'@id'        => "{$base}/#logo",
					'url'        => "{$base}/wp-content/themes/ipobulletin-v3.9.2/assets/logo-icon.png",
					'contentUrl' => "{$base}/wp-content/themes/ipobulletin-v3.9.2/assets/logo-icon.png",
					'caption'    => 'IPO Bulletin (ipobulletin.com)',
				),
				'sameAs'                   => array(
					'https://x.com/ipobulletin',
					'https://news.google.com/publications/ipobulletin',
				),
				'publishingPrinciples'     => "{$base}/about-us/",
				'correctionsPolicy'        => "{$base}/contact-us/",
				'ethicsPolicy'             => "{$base}/disclaimer/",
				'actionableFeedbackPolicy' => "{$base}/contact-us/",
				'areaServed'               => array( '@type' => 'Country', 'name' => 'India' ),
				'knowsAbout'               => array(
					'Initial Public Offering (IPO)',
					'Mainboard IPO India',
					'SME IPO India',
					'IPO Grey Market Premium (GMP)',
					'IPO Subscription Status',
					'IPO Allotment Status',
					'SEBI DRHP and RHP Filings',
					'NSE India',
					'BSE India',
				),
				'contactPoint'             => array(
					array( '@type' => 'ContactPoint', 'contactType' => 'editorial', 'email' => 'editorial@ipobulletin.com', 'url' => "{$base}/contact-us/" ),
					array( '@type' => 'ContactPoint', 'contactType' => 'customer support', 'email' => 'data@ipobulletin.com', 'url' => "{$base}/contact-us/" ),
					array( '@type' => 'ContactPoint', 'contactType' => 'public relations', 'email' => 'press@ipobulletin.com', 'url' => "{$base}/contact-us/" ),
					array( '@type' => 'ContactPoint', 'contactType' => 'grievance redressal officer', 'email' => 'grievance@ipobulletin.com', 'url' => "{$base}/contact-us/" ),
				),
			),
			array(
				'@type'           => 'WebSite',
				'@id'             => "{$base}/#website",
				'url'             => "{$base}/",
				'name'            => 'IPO Bulletin',
				'alternateName'   => $alt_names,
				'description'     => 'Track live IPO GMP today, upcoming Mainboard & SME IPO calendar, QIB/NII/Retail subscription status, Link Intime & KFintech allotment check, and NSE/BSE listing gains on IPO Bulletin (ipobulletin.com).',
				'inLanguage'      => 'en-IN',
				'publisher'       => array( '@id' => "{$base}/#organization" ),
				'hasPart'         => $has_part,
			),
			array(
				'@type'           => 'ItemList',
				'@id'             => "{$base}/#sitelinks",
				'name'            => 'IPO Bulletin Primary Navigation Sitelinks',
				'itemListElement' => $nav_elements,
			),
		),
	);
}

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
		// 1. Upgrade generic slogan H1 on the homepage to concise SEO H1 (<= 60 chars).
		$html = preg_replace(
			'#<h1([^>]*)>\s*Every IPO move,\s*tracked the moment it happens\.\s*</h1>#i',
			'<h1$1>IPO GMP Today, Upcoming IPOs &amp; Allotment</h1>',
			$html,
			1
		);
		// 2. Ensure homepage document title tag adheres strictly to 50–60 chars target.
		$html = preg_replace(
			'#<title[^>]*>.*?</title>#is',
			'<title>IPO GMP Today, Upcoming IPOs &amp; Allotment | IPO Bulletin</title>',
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
			'#(<div\s+class=["\']section-head["\']>\s*)<h1>Open IPOs</h1>(\s*<span\s+class=["\']meta["\']>)(.*?)(</span>\s*</div>)(.*?)(</(?:section|main)>)#is',
			'$1<h1>Open IPOs Today: Live Bidding &amp; Subscription</h1>$2Live open issues, confirmed upcoming schedule &amp; next-months IPO pipeline$4' . "\n\t\t" . $injected . "\n\t" . '$6',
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

// ---- Upcoming IPOs Automated Page Content Injection (1.3.4, zero theme edits):
// The theme's page-upcoming-ipos.php renders an empty .watch-empty box when no IPO has status=upcoming.
// Inject the automated post_content synced by research/ipo_calendar_updater.py
// (Open Now -> Opening Soon -> SEBI DRHP Pipeline -> Recently Listed) directly inside the main feed container.
add_action( 'template_redirect', function () {
	if ( is_admin() || ! is_page( 'upcoming-ipos' ) ) {
		return;
	}
	$page_id = get_queried_object_id();
	$content = $page_id ? trim( (string) get_post_field( 'post_content', $page_id ) ) : '';
	if ( '' === $content ) {
		return;
	}
	ob_start( function ( $html ) use ( $content ) {
		$injected = '<div class="entry-content ipob-upcoming-ipos-auto">' . $content . '</div>';
		$count    = 0;
		// 1. Safe replacement when watch-empty sits before </section> (theme standard)
		$replaced = preg_replace(
			'#<div\s+class=["\']watch-empty["\']>(?:(?!</section>).)*?</div>(?=\s*</section>)#is',
			$injected,
			$html,
			1,
			$count
		);
		if ( $count > 0 && is_string( $replaced ) ) {
			return $replaced;
		}
		// 2. Fallback: recursive/balanced tag matching for .watch-empty
		$replaced = preg_replace(
			'#<div\s+class=["\']watch-empty["\']>(?:[^<]*(?:<(?!\/?div\b)[^<]*)*|(?R))*</div>#is',
			$injected,
			$html,
			1,
			$count
		);
		if ( $count > 0 && is_string( $replaced ) ) {
			return $replaced;
		}
		return preg_replace(
			'#(</(?:section|main)>)#i',
			$injected . '$1',
			$html,
			1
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

// ---- Page Breadcrumb Trail Completion, Keyword H1 Upgrades & Footer Grievance Officer Restoration (1.3.2, zero theme edits):
// 1. page.php prints <p class="breadcrumb"><a href="...">Home</a></p> without the current page title.
// 2. Theme templates print generic 2-word <h1> headings; upgrade them to high-intent search keyword H1s.
// 3. If another plugin strips the 4th span (Grievance Officer) from .footer-contacts, restore it so the 4-column footer contact bar stays complete.
add_action( 'template_redirect', function () {
	if ( is_admin() ) {
		return;
	}
	$is_subpage = is_page() && ! is_front_page();
	$title      = $is_subpage ? trim( wp_strip_all_tags( get_the_title( get_queried_object_id() ) ) ) : '';
	$core       = $is_subpage ? ipob_hubs_core_page_seo() : null;
	ob_start( function ( $html ) use ( $is_subpage, $title, $core ) {
		if ( $is_subpage ) {
			$curr_year   = gmdate( 'Y' );
			$h1_upgrades = array(
				'#<h1>\s*Upcoming IPOs.*?\s*</h1>#is'               => '<h1>Upcoming IPOs ' . $curr_year . ': Dates, Price Bands &amp; Filings</h1>',
				'#<h1>\s*Open IPOs.*?\s*</h1>#is'                   => '<h1>Open IPOs Today: Live Bidding &amp; Subscription</h1>',
				'#<h1>\s*IPO GMP updates.*?\s*</h1>#is'             => '<h1>IPO GMP Today: Live Grey Market Premium &amp; Gains</h1>',
				'#<h1>\s*Recently listed IPOs.*?\s*</h1>#is'        => '<h1>Recently Listed IPOs: Listing Price &amp; Gains %</h1>',
				'#<h1>\s*Check IPO Allotment Status.*?\s*</h1>#is'  => '<h1>Check IPO Allotment Status: Link Intime &amp; KFintech</h1>',
				'#<h1>\s*Indian indices.*?\s*</h1>#is'              => '<h1>Live Indian Stock Market Indices: NIFTY 50 &amp; SENSEX</h1>',
				'#<h1>\s*About IPO Bulletin.*?\s*</h1>#is'          => '<h1>About IPO Bulletin: India’s IPO Research Desk</h1>',
				'#<h1>\s*Contact IPO Bulletin.*?\s*</h1>#is'        => '<h1>Contact IPO Bulletin: Editorial &amp; Grievance Desk</h1>',
			);
			foreach ( $h1_upgrades as $pattern => $replacement ) {
				$html = preg_replace( $pattern, $replacement, $html, 1 );
			}
			if ( $core && ! empty( $core['title'] ) ) {
				$html = preg_replace(
					'#<title[^>]*>.*?</title>#is',
					'<title>' . esc_html( $core['title'] ) . '</title>',
					$html,
					1
				);
			}
		}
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

// ---- Robots.txt: Disallow /?s= while preserving sitemaps and API endpoints
add_filter( 'robots_txt', function ( $output, $public ) {
	$rule = "Disallow: /?s=\nDisallow: /*?s=\n";
	if ( false === strpos( $output, 'Disallow: /?s=' ) ) {
		$output .= $rule;
	}
	return $output;
}, 20, 2 );

// ---- Company Page & Hub SEO Sanitizer: Enforce exactly 1 meta description, 1 canonical,
// full OG & Twitter card tags, and exactly 1 BreadcrumbList, 1 Organization, 1 WebSite in schema.
add_action( 'template_redirect', function () {
	if ( is_admin() ) {
		return;
	}
	$view = ipob_hubs_current_view();
	if ( ! $view ) {
		return;
	}
	ob_start( function ( $html ) use ( $view ) {
		// 1. Enforce Title <= 60 chars
		$target_title = ipob_hubs_view_document_title( $view );
		$html         = preg_replace(
			'#<title[^>]*>.*?</title>#is',
			'<title>' . esc_html( $target_title ) . '</title>',
			$html,
			1
		);

		// 2. Deduplicate <link rel="canonical"> to exactly 1
		$canon_url = ( 'archive' === $view['type'] ) ? ipob_hubs_archive_canonical( $view['filters'] ) : get_term_link( $view['term'] );
		if ( ! is_wp_error( $canon_url ) ) {
			$html = preg_replace( '#<link[^>]+rel=["\']canonical["\'][^>]*>\s*#i', '', $html );
			$html = preg_replace(
				'#(<head[^>]*>)#i',
				'$1' . "\n" . '<link rel="canonical" href="' . esc_url( $canon_url ) . '" />',
				$html,
				1
			);
		}

		// 3. Deduplicate <meta name="description"> to exactly 1
		$target_desc = ipob_hubs_view_description( $view );
		$html        = preg_replace( '#<meta[^>]+name=["\']description["\'][^>]*>\s*#i', '', $html );
		$html        = preg_replace(
			'#(<head[^>]*>)#i',
			'$1' . "\n" . '<meta name="description" content="' . esc_attr( $target_desc ) . '" />',
			$html,
			1
		);

		// 4. Ensure complete OpenGraph and Twitter tags in <head>
		$og_tags = array(
			'og:title'            => $target_title,
			'og:description'      => $target_desc,
			'og:type'             => 'website',
			'og:url'              => ! is_wp_error( $canon_url ) ? $canon_url : '',
			'og:image'            => home_url( '/wp-content/themes/ipobulletin-v4/assets/logo-icon.png' ),
			'twitter:card'        => 'summary_large_image',
			'twitter:title'       => $target_title,
			'twitter:description' => $target_desc,
			'twitter:image'       => home_url( '/wp-content/themes/ipobulletin-v4/assets/logo-icon.png' ),
		);
		$injections = '';
		foreach ( $og_tags as $prop => $val ) {
			if ( false === strpos( $prop, 'twitter:' ) ) {
				if ( ! preg_match( '#<meta[^>]+property=["\']' . preg_quote( $prop, '#' ) . '["\']#i', $html ) ) {
					$injections .= '<meta property="' . esc_attr( $prop ) . '" content="' . esc_attr( $val ) . '" />' . "\n";
				}
			} else {
				if ( ! preg_match( '#<meta[^>]+name=["\']' . preg_quote( $prop, '#' ) . '["\']#i', $html ) ) {
					$injections .= '<meta name="' . esc_attr( $prop ) . '" content="' . esc_attr( $val ) . '" />' . "\n";
				}
			}
		}
		if ( $injections ) {
			$html = preg_replace( '#(<head[^>]*>)#i', '$1' . "\n" . $injections, $html, 1 );
		}

		// 5. JSON-LD Schema Deduplication: 1 BreadcrumbList, 1 Organization, 1 WebSite, keeping Event & FAQPage
		$seen_types = array();
		$html = preg_replace_callback(
			'#<script\s+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>#is',
			function ( $m ) use ( &$seen_types ) {
				$raw = trim( $m[1] );
				$data = json_decode( $raw, true );
				if ( ! is_array( $data ) ) {
					return $m[0];
				}
				if ( ! isset( $data['@graph'] ) ) {
					$stype = $data['@type'] ?? '';
					if ( in_array( $stype, array( 'Event', 'FAQPage' ), true ) ) {
						return $m[0];
					}
					if ( in_array( $stype, array( 'BreadcrumbList', 'Organization', 'NewsMediaOrganization', 'WebSite', 'CollectionPage' ), true ) ) {
						if ( isset( $seen_types[ $stype ] ) ) {
							return '';
						}
						$seen_types[ $stype ] = true;
					}
					return $m[0];
				}
				if ( isset( $seen_types['has_primary_graph'] ) ) {
					return '';
				}
				$seen_types['has_primary_graph'] = true;
				foreach ( $data['@graph'] as $node ) {
					if ( is_array( $node ) && ! empty( $node['@type'] ) ) {
						$types = is_array( $node['@type'] ) ? $node['@type'] : array( $node['@type'] );
						foreach ( $types as $t ) {
							$seen_types[ $t ] = true;
						}
					}
				}
				return $m[0];
			},
			$html
		);

		return $html;
	} );
}, 1 );

// ---- IndexNow Key Verification Endpoint:
// Serves the official IndexNow verification key 8b214e03477da894176ae9ff4afc0556 as text/plain.
add_action( 'init', function () {
	$uri = isset( $_SERVER['REQUEST_URI'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REQUEST_URI'] ) ) : '';
	if ( false !== strpos( $uri, '8b214e03477da894176ae9ff4afc0556' ) ) {
		header( 'Content-Type: text/plain; charset=utf-8' );
		header( 'X-Robots-Tag: noindex' );
		echo "8b214e03477da894176ae9ff4afc0556\n";
		exit;
	}
} );
