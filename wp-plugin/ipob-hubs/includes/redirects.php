<?php
/**
 * When a hub term's slug changes (e.g. an NSE symbol is renamed), the old slug is kept as term meta
 * `old_slug` (one row per old slug) and requests to the old URL get a 301 to the new one.
 */

defined( 'ABSPATH' ) || exit;

$GLOBALS['ipob_hubs_slug_before_edit'] = array();

add_action( 'edit_terms', function ( $term_id, $taxonomy ) {
	if ( ! isset( IPOB_HUBS_TAXONOMIES[ $taxonomy ] ) ) {
		return;
	}
	$term = get_term( $term_id, $taxonomy );
	if ( $term && ! is_wp_error( $term ) ) {
		$GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ] = $term->slug;
	}
}, 10, 2 );

add_action( 'edited_term', function ( $term_id, $tt_id, $taxonomy ) {
	if ( ! isset( IPOB_HUBS_TAXONOMIES[ $taxonomy ], $GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ] ) ) {
		return;
	}
	$old  = $GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ];
	$term = get_term( $term_id, $taxonomy );
	if ( $term && ! is_wp_error( $term ) && $old !== $term->slug ) {
		ipob_hubs_remember_old_slug( $term_id, $old );
	}
	unset( $GLOBALS['ipob_hubs_slug_before_edit'][ $term_id ] );
}, 10, 3 );

function ipob_hubs_remember_old_slug( $term_id, $old_slug ) {
	$old_slug = sanitize_title( $old_slug );
	if ( $old_slug && ! in_array( $old_slug, get_term_meta( $term_id, 'old_slug', false ), true ) ) {
		add_term_meta( $term_id, 'old_slug', $old_slug );
	}
}

/** Term (any hub taxonomy matching $base) that used to have $slug, or null. */
function ipob_hubs_find_by_old_slug( $taxonomy, $slug ) {
	$terms = get_terms(
		array(
			'taxonomy'   => $taxonomy,
			'hide_empty' => false,
			'number'     => 1,
			'meta_query' => array( array( 'key' => 'old_slug', 'value' => sanitize_title( $slug ) ) ),
		)
	);
	return ( ! is_wp_error( $terms ) && $terms ) ? $terms[0] : null;
}

// Static 301 redirect map for known GSC 404 URLs, junk hubs & legacy endpoints
// Targets must be strong pages: published articles or hubs with >= 2 posts, never empty/noindexed pages
const IPOB_HUBS_LEGACY_301_MAP = array(
	'ipo/tata-capital-limited-4'                    => 'listed-ipos',
	'ipo/ather-energy-limited-3'                    => 'listed-ipos',
	'ipo/ather-energy-limited-4'                    => 'listed-ipos',
	'ipo/anthropic-ipo'                             => 'upcoming-ipos',
	'ipo/anthropic-s-ipo'                           => 'upcoming-ipos',
	'ipo/airtel-money-ipo'                          => 'upcoming-ipos',
	'ipo/airtel-money-london-ipo'                   => 'upcoming-ipos',
	'ipo/fintech-ipo'                               => 'upcoming-ipos',
	'ipo/tata-leadership-transition-potential-ipo' => 'market-analysis/tata-leadership-transition-potential-ipo-sp-global-assesses-credit-impact',
	'ipo/tata-sons-ipo'                             => 'ipo-news-analysis/tata-sons-ipo-preview-valuation-metrics-what-grey-market-signals',
	'ipo/bank-of-baroda-ipo'                        => 'ipo',
	'ipo/anchor-investor-portion-ipo'               => 'ipo',
	'ipo/asba-process-ipo'                          => 'ipo',
	'ipo/ai-ipo'                                    => 'upcoming-ipos',
	'ipo/ashish-kacholia-ipo'                       => 'ipo',
	'contact-us-2'                                  => 'contact-us',
	'gmp-update'                                    => 'gmp-updates',
	'gmp-update/feed'                               => 'gmp-updates',
);



// Redirect legacy /?page_id=3 to /privacy-policy/
add_action( 'template_redirect', function () {
	if ( isset( $_GET['page_id'] ) && '3' === (string) $_GET['page_id'] ) {
		wp_safe_redirect( home_url( '/privacy-policy/' ), 301 );
		exit;
	}
}, 0 );

// Normalize legacy taxonomies & known GSC 404 paths
add_action( 'template_redirect', function () {
	$path = trim( (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	if ( '' === $path ) {
		return;
	}
	if ( 'gmp-update' === $path || 'gmp-update/feed' === $path ) {
		wp_safe_redirect( home_url( '/gmp-updates/' ), 301 );
		exit;
	}
	if ( 0 === strpos( $path, 'gmp-update/' ) ) {
		$new_path = preg_replace( '#^gmp-update/#', 'gmp-updates/', $path );
		wp_safe_redirect( home_url( '/' . $new_path . '/' ), 301 );
		exit;
	}
	if ( 0 === strpos( $path, 'listing-update/' ) ) {
		$new_path = preg_replace( '#^listing-update/#', 'listing-day-reviews/', $path );
		wp_safe_redirect( home_url( '/' . $new_path . '/' ), 301 );
		exit;
	}
	if ( isset( IPOB_HUBS_LEGACY_301_MAP[ $path ] ) ) {
		wp_safe_redirect( home_url( '/' . IPOB_HUBS_LEGACY_301_MAP[ $path ] . '/' ), 301 );
		exit;
	}
}, 1 );

add_action( 'template_redirect', function () {
	if ( ! is_404() ) {
		return;
	}
	$path = trim( (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	foreach ( IPOB_HUBS_TAXONOMIES as $tax => $cfg ) {
		if ( preg_match( '#^' . preg_quote( $cfg['slug'], '#' ) . '/([^/]+)$#', $path, $m ) ) {
			$raw_slug = $m[1];
			$term = ipob_hubs_find_by_old_slug( $tax, $raw_slug );
			// Fallback: strip trailing -\d+ and optional -limited (e.g. tata-capital-limited-4 -> tata-capital-ipo)
			if ( ! $term && preg_match( '#^(.+?)(?:-limited)?-\d+$#', $raw_slug, $sm ) ) {
				$candidate_base = $sm[1];
				$candidates     = array( $candidate_base . '-ipo', $candidate_base, $candidate_base . '-limited' );
				foreach ( $candidates as $c_slug ) {
					$c_term = get_term_by( 'slug', $c_slug, $tax );
					if ( $c_term && ! is_wp_error( $c_term ) ) {
						$term = $c_term;
						break;
					}
					$c_term = ipob_hubs_find_by_old_slug( $tax, $c_slug );
					if ( $c_term ) {
						$term = $c_term;
						break;
					}
				}
			}
			if ( $term ) {
				// Target must be a strong page: >= 2 posts, or best published article, else /listed-ipos/
				if ( (int) $term->count >= 2 ) {
					$url = get_term_link( $term );
					if ( ! is_wp_error( $url ) ) {
						wp_safe_redirect( $url, 301 );
						exit;
					}
				} else {
					$posts = get_posts( array(
						'post_type'   => 'post',
						'post_status' => 'publish',
						'numberposts' => 1,
						'tax_query'   => array(
							array(
								'taxonomy' => $tax,
								'field'    => 'term_id',
								'terms'    => $term->term_id,
							),
						),
					) );
					if ( ! empty( $posts ) ) {
						wp_safe_redirect( get_permalink( $posts[0]->ID ), 301 );
						exit;
					}
					// Fallback to listed-ipos instead of empty/noindexed hub
					wp_safe_redirect( home_url( '/listed-ipos/' ), 301 );
					exit;
				}
			}
		}
	}
}, 2 );

