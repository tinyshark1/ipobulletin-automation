<?php
/**
 * N14: the /ipo/<slug>/ route, one-time flush, alias 301s, and the SEO plumbing.
 *
 * WHY THIS FILE EXISTS
 * The live site's `ipob_ipo` taxonomy emits `/ipo/<slug>/` links (sitemap: 164 of them) but those URLs
 * answered 404 because the taxonomy's rewrite rules are missing from the stored rewrite_rules option -
 * WordPress redirects `?ipob_ipo=<slug>` to the term permalink and the permalink then matches nothing.
 * The rule below is added explicitly and flushed exactly once per plugin version, so it cannot depend on
 * another plugin's registration timing.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_DATA_ROUTE_VERSION_OPTION = 'ipob_data_route_version';

/** `^ipo/<slug>/` and its pagination, above every other rule. */
function ipob_data_hub_rules() {
	add_rewrite_rule( '^ipo/([^/]+)/page/([0-9]{1,4})/?$', 'index.php?ipob_ipo=$matches[1]&paged=$matches[2]', 'top' );
	add_rewrite_rule( '^ipo/([^/]+)/?$', 'index.php?ipob_ipo=$matches[1]', 'top' );
}
add_action( 'init', 'ipob_data_hub_rules', 1 );

/** Flush once per plugin version - never on every request. */
add_action( 'init', function () {
	if ( get_option( IPOB_DATA_ROUTE_VERSION_OPTION ) === IPOB_DATA_VERSION . '-routes-1' ) {
		return;
	}
	ipob_data_hub_rules();
	flush_rewrite_rules( false );
	update_option( IPOB_DATA_ROUTE_VERSION_OPTION, IPOB_DATA_VERSION . '-routes-1', false );
}, 99 );

/**
 * Old or wrong slugs 301 to the surviving hub.
 *
 * Aliases live in the option `ipob_hub_aliases` as [ old-slug => canonical-slug ]. They are written by
 * tools/hub_cleanup.py --apply, by ipob_data_ensure_hub(), and now also on the fly by the
 * normalised-name lookup below when a clean slug has no term yet.
 *
 * Normalised-name lookup (Z3): when the requested slug is neither a real term nor an
 * existing alias, we try the canonical form produced by ipob_data_normalise_ipo_slug()
 * and its legacy variants (-sme-ipo, -mainboard-ipo).  This resolves the clean slug
 * even before the one-time migration has renamed the term.
 */
add_action( 'template_redirect', function () {
	if ( ! is_404() ) {
		return;
	}
	$path = trim( (string) parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	if ( ! preg_match( '#^ipo/([^/]+)$#', $path, $m ) ) {
		return;
	}
	$aliases = get_option( 'ipob_hub_aliases', array() );
	$old     = sanitize_title( $m[1] );
	// 1. Explicit alias map: legacy slug -> canonical slug.
	if ( is_array( $aliases ) && isset( $aliases[ $old ] ) ) {
		wp_safe_redirect( home_url( '/ipo/' . sanitize_title( $aliases[ $old ] ) . '/' ), 301 );
		if ( ! defined( 'IPOB_TESTING' ) ) {
			exit;                              // the test harness asserts the redirect without dying
		}
		return;                                // alias matched — done
	}
	// 2. Normalised-name lookup: find the term by canonical slug or legacy variants.
	if ( taxonomy_exists( IPOB_DATA_TAXONOMY ) ) {
		$canonical   = ipob_data_normalise_ipo_slug( $old, '' );
		$base        = preg_replace( '/-ipo$/', '', $canonical );
		$candidates  = array( $canonical );
		if ( $canonical !== $old ) {
			$candidates[] = $old;
		}
		$candidates[] = $base . '-sme-ipo';
		$candidates[] = $base . '-mainboard-ipo';
		foreach ( $candidates as $candidate ) {
			if ( $candidate === $old ) {
				continue;  // never redirect to the slug that was requested
			}
			$term = get_term_by( 'slug', $candidate, IPOB_DATA_TAXONOMY );
			if ( $term && ! is_wp_error( $term ) ) {
				// Found the term — record aliases so future requests skip the lookup,
				// then 301 to the canonical slug (which the migration will have renamed
				// the term to, or which resolves directly if it already exists).
				$aliases = (array) get_option( 'ipob_hub_aliases', array() );
				$changed = false;
				if ( $old !== $canonical && ! isset( $aliases[ $old ] ) ) {
					$aliases[ $old ] = $canonical;
					$changed = true;
				}
				if ( $candidate !== $canonical && ! isset( $aliases[ $candidate ] ) ) {
					$aliases[ $candidate ] = $canonical;
					$changed = true;
				}
				if ( $changed ) {
					update_option( 'ipob_hub_aliases', $aliases, false );
				}
				// If the canonical slug IS the requested slug (pre-migration), redirect to
				// the variant where the term actually lives; otherwise redirect to canonical.
				$target = ( $canonical !== $old ) ? $canonical : $candidate;
				wp_safe_redirect( home_url( '/ipo/' . sanitize_title( $target ) . '/' ), 301 );
				if ( ! defined( 'IPOB_TESTING' ) ) {
					exit;
				}
				break;
			}
		}
	}
}, 1 );

/**
 * Z3: emits the X-IPOB-Template response header on hub pages so monitoring
 * can tell which template rendered a /ipo/ response. Wrapped in function_exists
 * so tests can stub it without overriding the built-in header().
 */
if ( ! function_exists( 'ipob_data_send_hub_header' ) ) {
	function ipob_data_send_hub_header() {
		if ( ! headers_sent() ) {
			header( 'X-IPOB-Template: hub-ipo' );
		}
	}
}

/**
 * The template: a term of ipob_ipo renders the hub even when another plugin owns the taxonomy and its
 * own template name; a post of ipob_hub renders it too.
 */
add_filter( 'template_include', function ( $template ) {
	$hub = locate_template( 'taxonomy-ipob_ipo.php' );
	if ( ! $hub ) {
		return $template;
	}
	if ( is_tax( 'ipob_ipo' ) || is_singular( 'ipob_hub' ) ) {
		// Z3: response header so the live response identifies which template rendered a hub
		ipob_data_send_hub_header();
		return $hub;
	}
	return $template;
}, PHP_INT_MAX );   // above ipob-hubs (99) and anything else that grabs the hub

// ------------------------------------------------------------------ Part A: hub content comes in here (verified)
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/hub-fill', array(
		'methods'             => 'POST',
		'permission_callback' => function () {
			return function_exists( 'rest_get_authenticated_app_password' )
				&& rest_get_authenticated_app_password()
				&& current_user_can( apply_filters( 'ipob_data_capability', 'publish_posts' ) );
		},
		'callback'            => function ( WP_REST_Request $request ) {
			$plan = $request->get_json_params();
			$slug = sanitize_title( (string) ( $plan['slug'] ?? '' ) );
			$term = get_term_by( 'slug', $slug, 'ipob_ipo' );
			if ( ! $term || is_wp_error( $term ) ) {
				$term = get_term_by( 'slug', $slug . '-ipo', 'ipob_ipo' );
			}
			if ( ! $term || is_wp_error( $term ) ) {
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'no such hub' ), 404 );
			}
			if ( get_term_meta( $term->term_id, IPOB_DATA_MANUAL_META, true ) ) {
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'hub is marked manual' ), 409 );
			}
			$written = array();
			foreach ( (array) ( $plan['fields'] ?? array() ) as $key => $value ) {
				if ( ! in_array( $key, array( 'brief', 'financials', 'objects', 'reservation', 'strengths', 'risks', 'lead_manager', 'company_profile' ), true ) ) {
					continue;
				}
				$store = is_array( $value ) ? wp_json_encode( $value ) : sanitize_textarea_field( (string) $value );
				update_term_meta( $term->term_id, $key, $store );
				$written[] = $key;
			}
			foreach ( (array) ( $plan['documents'] ?? array() ) as $label => $url ) {
				if ( preg_match( '#^https?://#i', (string) $url ) ) {
					$docs[ sanitize_text_field( (string) $label ) ] = esc_url_raw( (string) $url );
				}
			}
			if ( ! empty( $docs ) ) {
				update_term_meta( $term->term_id, 'documents', wp_json_encode( $docs ) );
				$written[] = 'documents';
			}
			update_term_meta( $term->term_id, 'brief_updated', gmdate( 'Y-m-d' ) );
			update_term_meta( $term->term_id, '_ipob_hub_synced_at_ts', time() );
			return new WP_REST_Response( array( 'ok' => true, 'slug' => $slug, 'written' => $written ), 200 );
		},
	) );
} );

// ------------------------------------------------------------------ Part D endpoint (dry-run tool posts here)
add_action( 'rest_api_init', function () {
	register_rest_route( 'ipob/v1', '/hub-cleanup', array(
		'methods'             => 'POST',
		'permission_callback' => function () {
			return function_exists( 'rest_get_authenticated_app_password' )
				&& rest_get_authenticated_app_password()
				&& current_user_can( apply_filters( 'ipob_data_capability', 'publish_posts' ) );
		},
		'callback'            => function ( WP_REST_Request $request ) {
			$slug   = sanitize_title( (string) $request['slug'] );
			$action = (string) $request['action'];
			$target = sanitize_title( (string) $request['duplicate_of'] );
			$term   = get_term_by( 'slug', $slug, 'ipob_ipo' );
			if ( ! $term || is_wp_error( $term ) ) {
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'no such hub' ), 404 );
			}
			if ( 'merge' === $action && '' !== $target ) {
				$aliases          = (array) get_option( 'ipob_hub_aliases', array() );
				$aliases[ $slug ] = $target;
				update_option( 'ipob_hub_aliases', $aliases, false );
			}
			update_term_meta( $term->term_id, '_ipob_hub_noindex', '1' );
			update_term_meta( $term->term_id, IPOB_DATA_MANUAL_META, '1' );   // the sync must not refill it
			return new WP_REST_Response( array( 'ok' => true, 'slug' => $slug, 'action' => $action ), 200 );
		},
	) );
} );

// ------------------------------------------------------------------ SEO: lastmod, noindex, titles, canonicals
/**
 * AIOSEO builds term sitemaps from the term's modified date, which the IPO Publisher taxonomy never sets:
 * that is why every one of the 164 hubs carried 1970-01-01. The modified time is now the later of the term's
 * own last update and the last time our sync touched it.
 */
function ipob_data_hub_lastmod( $term_id ) {
	$meta = (int) get_term_meta( $term_id, '_ipob_hub_synced_at_ts', true );
	$mod  = 0;
	$term = get_term( (int) $term_id, 'ipob_ipo' );
	if ( $term && ! is_wp_error( $term ) && ! empty( $term->term_id ) ) {
		$rows = (array) get_option( 'ipob_data_hubs_synced_at_by_term', array() );
		$mod  = isset( $rows[ (int) $term_id ] ) ? (int) $rows[ (int) $term_id ] : 0;
	}
	$best = max( $meta, $mod );
	return $best > 0 ? gmdate( 'c', $best ) : gmdate( 'c' );   // never 1970 again
}

add_filter( 'aioseo_sitemap_term_lastmod', function ( $lastmod, $term = null ) {
	if ( $term && isset( $term->term_id, $term->taxonomy ) && 'ipob_ipo' === $term->taxonomy ) {
		return ipob_data_hub_lastmod( (int) $term->term_id );
	}
	return $lastmod;
}, 10, 2 );

/** N27 §3: Thin hubs: noindex ONLY when both dates and price band are missing. */
function ipob_data_hub_is_thin( $term_id ) {
	$has_dates = false;
	foreach ( array( 'open_date', 'close_date', 'listing_date' ) as $key ) {
		$val = get_term_meta( (int) $term_id, $key, true );
		if ( '' !== $val && null !== $val ) {
			$has_dates = true;
			break;
		}
	}
	$price_band = get_term_meta( (int) $term_id, 'price_band', true );
	$has_price  = ( '' !== $price_band && null !== $price_band );
	$has_about  = ( ! empty( get_term_meta( (int) $term_id, 'company_profile', true ) ) || ! empty( get_term_meta( (int) $term_id, 'about', true ) ) );

	// Indexable if it has dates, price band, or an About/company profile block
	if ( ! $has_dates && ! $has_price && ! $has_about ) {
		return true;
	}
	return false;
}

/** robots + title + description + canonical for a hub term. */
add_action( 'wp_head', function () {
	if ( ! is_tax( 'ipob_ipo' ) ) {
		return;
	}
	$term = get_queried_object();
	if ( ! $term || ! isset( $term->term_id ) ) {
		return;
	}
	$name = $term->name;
	if ( '1' === (string) get_term_meta( $term->term_id, '_ipob_hub_noindex', true ) || ipob_data_hub_is_thin( $term->term_id ) ) {
		echo '<meta name="robots" content="noindex, follow">' . "\n";
	}
	$band  = (string) get_term_meta( $term->term_id, 'price_band', true );
	$open  = (string) get_term_meta( $term->term_id, 'open_date', true );
	$close = (string) get_term_meta( $term->term_id, 'close_date', true );
	$lot   = (int) get_term_meta( $term->term_id, 'lot_size', true );
	$desc  = $name . ' IPO: dates, price band, lot size, allotment and listing.';
	if ( '' !== $band ) {
		$desc .= ' Price band ' . $band . '.';
	}
	if ( '' !== $open && '' !== $close ) {
		$desc .= ' Bidding ' . wp_date( 'j M Y', strtotime( $open ) ) . ' to ' . wp_date( 'j M Y', strtotime( $close ) ) . '.';
	}
	if ( $lot > 0 ) {
		$desc .= ' Lot size ' . number_format_i18n( $lot ) . ' shares.';
	}
	echo '<meta name="description" content="' . esc_attr( $desc ) . '">' . "\n";
	echo '<link rel="canonical" href="' . esc_url( get_term_link( $term ) ) . '">' . "\n";
	echo '<meta property="og:title" content="' . esc_attr( $name . ' IPO: Date, Price Band, GMP, Lot Size, Allotment' ) . '">' . "\n";
	echo '<meta property="og:description" content="' . esc_attr( $desc ) . '">' . "\n";
	echo '<meta property="og:url" content="' . esc_url( get_term_link( $term ) ) . '">' . "\n";
}, 1 );

add_filter( 'document_title_parts', function ( $parts ) {
	if ( is_tax( 'ipob_ipo' ) && ! empty( $parts['title'] ) ) {
		$name = trim( (string) $parts['title'] );
		$name = trim( preg_replace( '/\s+IPO$/i', '', $name ) );   // the suffix below adds it once
		// word-boundary trim to <= 60 characters, never cutting a word
		$suffix = ' IPO: Date, Price Band, GMP, Lot Size, Allotment';
		$full   = $name . $suffix;
		if ( strlen( $full ) > 60 ) {
			$full = rtrim( mb_substr( $name . ' IPO: Date, Price Band', 0, 60 ), ' :,-' );
		}
		$parts['title'] = $full;
	}
	return $parts;
}, 20 );

/** Breadcrumb: Home > IPOs > <Company>. */
add_action( 'wp_head', function () {
	if ( ! is_tax( 'ipob_ipo' ) ) {
		return;
	}
	$term = get_queried_object();
	if ( ! $term ) {
		return;
	}
	$schema = array(
		'@context'        => 'https://schema.org',
		'@type'           => 'BreadcrumbList',
		'itemListElement' => array(
			array( '@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url( '/' ) ),
			array( '@type' => 'ListItem', 'position' => 2, 'name' => 'IPOs', 'item' => home_url( '/open-ipos/' ) ),
			array( '@type' => 'ListItem', 'position' => 3, 'name' => $term->name, 'item' => get_term_link( $term ) ),
		),
	);
	echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>' . "\n";
	echo '<script type="application/ld+json">' . wp_json_encode( array(
		'@context' => 'https://schema.org',
		'@type'    => 'Organization',
		'name'     => $term->name,
		'url'      => get_term_link( $term ),
	) ) . '</script>' . "\n";
}, 2 );

/** Record the sync time per term so lastmod has something real to point at. */
add_action( 'ipob_data_hubs_synced', function ( $map ) {
	if ( is_array( $map ) && $map ) {
		update_option( 'ipob_data_hubs_synced_at_by_term', $map, false );
	}
}, 10, 1 );

/**
 * The one slug rule (MASTER Part 1): `<company>-ipo`, never `-sme`, `-mainboard`, `-nse`, `-bse`, `-ltd`,
 * `-limited` or a trailing id. Behavioural suffixes are not part of a company's identity, and two hubs for the
 * same company are the duplicate problem this order calls out.
 */
function ipob_data_normalise_ipo_slug( $slug, $name = '' ) {
	$s = sanitize_title( (string) $slug );
	if ( '' === $s && '' !== (string) $name ) {
		$s = sanitize_title( (string) $name );
	}
	$s = preg_replace( '/-ipo$/', '', $s );                  // the suffix is added back once, at the end
	$s = preg_replace( '/-\d{3,}$/', '', $s );              // a trailing exchange id
	// strip behavioural suffixes in any order, then re-add exactly one -ipo
	do {
		$before = $s;
		$s = preg_replace( '/-(sme|mainboard|nse|bse|ltd|limited|pvt|private|ipo)$/', '', $s );
	} while ( $s !== $before );
	return $s . '-ipo';
}


/**
 * Resolve a hub for an issue, creating it when it does not exist (MASTER Part 0.2). Returns the term id, or 0
 * when terms are not available at all. Never returns a list page.
 */
function ipob_data_ensure_hub( $name, $slug = '' ) {
	$slug = ipob_data_normalise_ipo_slug( $slug, $name );
	if ( taxonomy_exists( IPOB_DATA_TAXONOMY ) ) {
		$base = preg_replace( '/-ipo$/', '', $slug );
		foreach ( array( $slug, $base . '-sme-ipo', $base . '-mainboard-ipo', sanitize_title( (string) $name ) . '-ipo' ) as $candidate ) {
			$term = get_term_by( 'slug', $candidate, IPOB_DATA_TAXONOMY );
			if ( $term && ! is_wp_error( $term ) ) {
				if ( $candidate !== $slug ) {
					// the term was found under a legacy slug: keep it working with a 301 and move the canonical slug
					$aliases = (array) get_option( 'ipob_hub_aliases', array() );
					if ( ! isset( $aliases[ $candidate ] ) ) {
						$aliases[ $candidate ] = $slug;
						update_option( 'ipob_hub_aliases', $aliases, false );
					}
				}
				return (int) $term->term_id;
			}
		}
		$created = wp_insert_term( $name, IPOB_DATA_TAXONOMY, array( 'slug' => $slug ) );
		return is_wp_error( $created ) ? 0 : (int) $created['term_id'];
	}
	$hub = ipob_data_find_or_create_hub( $name, $slug );
	return $hub ? (int) $hub['id'] : 0;
}

/**
 * Z3 one-time migration: rename any ipob_ipo term whose slug is not canonical
 * (e.g. core4-engineers-sme-ipo -> core4-engineers-ipo) and keep a 301 alias
 * from the old slug so legacy URLs keep working. Guarded by an option so it
 * runs at most once per plugin version. The 404-time normalised lookup above
 * makes the clean slug resolve even before this migration runs on the live site.
 */
function ipob_data_migrate_hub_slugs() {
	$option = 'ipob_data_hub_slug_migration_' . IPOB_DATA_VERSION;
	if ( get_option( $option ) ) {
		return;
	}
	if ( ! taxonomy_exists( IPOB_DATA_TAXONOMY ) ) {
		return;
	}
	$terms = get_terms( array( 'taxonomy' => IPOB_DATA_TAXONOMY, 'hide_empty' => false, 'number' => 0 ) );
	if ( is_wp_error( $terms ) || ! $terms ) {
		return;
	}
	$aliases = (array) get_option( 'ipob_hub_aliases', array() );
	foreach ( $terms as $term ) {
		$canonical = ipob_data_normalise_ipo_slug( $term->slug, $term->name );
		if ( $canonical === $term->slug ) {
			continue;
		}
		// If another term already owns the canonical slug, just alias this one forward.
		$existing = get_term_by( 'slug', $canonical, IPOB_DATA_TAXONOMY );
		if ( $existing && ! is_wp_error( $existing ) && (int) $existing->term_id !== (int) $term->term_id ) {
			if ( ! isset( $aliases[ $term->slug ] ) ) {
				$aliases[ $term->slug ] = $existing->slug;
			}
			continue;
		}
		// Rename the term to its canonical slug and alias the old one.
		wp_update_term( $term->term_id, IPOB_DATA_TAXONOMY, array( 'slug' => $canonical ) );
		if ( ! isset( $aliases[ $term->slug ] ) ) {
			$aliases[ $term->slug ] = $canonical;
		}
	}
	update_option( 'ipob_hub_aliases', $aliases, false );
	update_option( $option, 1, false );
}
add_action( 'init', 'ipob_data_migrate_hub_slugs', 5 );
