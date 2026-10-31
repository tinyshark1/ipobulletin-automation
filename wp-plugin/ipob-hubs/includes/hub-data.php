<?php
/**
 * View models for hub pages. Every data block is included only when all of its fields are present;
 * nothing is estimated and no placeholder ("N/A", "TBA") is ever produced.
 */

defined( 'ABSPATH' ) || exit;

const IPOB_HUBS_MAX_POSTS = 500;

if ( ! function_exists( 'ipob_ist_format' ) ) {
	function ipob_ist_format( $ts_or_iso = null, $fmt = 'j M Y, H:i' ) {
		$tz = new DateTimeZone( 'Asia/Kolkata' );
		if ( empty( $ts_or_iso ) || 'now' === $ts_or_iso ) {
			$dt = new DateTimeImmutable( 'now', $tz );
		} elseif ( $ts_or_iso instanceof DateTimeInterface ) {
			$dt = DateTimeImmutable::createFromInterface( $ts_or_iso )->setTimezone( $tz );
		} elseif ( is_numeric( $ts_or_iso ) ) {
			$dt = ( new DateTimeImmutable( '@' . (int) $ts_or_iso ) )->setTimezone( $tz );
		} else {
			try {
				$str = trim( (string) $ts_or_iso );
				if ( stripos( $str, 'IST' ) !== false ) {
					$cleaned = trim( str_ireplace( 'IST', '', $str ) );
					$dt = new DateTimeImmutable( $cleaned, $tz );
				} elseif ( preg_match( '/(Z|[+-]\\d{2}(:?\\d{2})?)$/i', $str ) ) {
					$dt = ( new DateTimeImmutable( $str ) )->setTimezone( $tz );
				} else {
					$dt = ( new DateTimeImmutable( $str, new DateTimeZone( 'UTC' ) ) )->setTimezone( $tz );
				}
			} catch ( Exception $e ) {
				return '';
			}
		}
		return $dt->format( $fmt );
	}
}

function ipob_hubs_ist( $unix ) {
	return ipob_ist_format( $unix, 'j M Y, g:i A' ) . ' IST';
}

function ipob_hubs_today() {
	return ipob_ist_format( 'now', 'Y-m-d' );
}

/** Posts tagged with $term, oldest first (the "story so far"). */
function ipob_hubs_term_posts( $term ) {
	$q = new WP_Query(
		array(
			'post_type'           => 'post',
			'post_status'         => 'publish',
			'posts_per_page'      => IPOB_HUBS_MAX_POSTS,
			'orderby'             => 'date',
			'order'               => 'ASC',
			'no_found_rows'       => true,
			'ignore_sticky_posts' => true,
			'tax_query'           => array(
				array( 'taxonomy' => $term->taxonomy, 'field' => 'term_id', 'terms' => $term->term_id ),
			),
		)
	);
	return $q->posts;
}

/** IPO status: editor-set term meta wins, else derived from confirmed dates, else ''. */
function ipob_hubs_status( $meta_status, $dates ) {
	if ( $meta_status ) {
		return $meta_status;
	}
	$today = ipob_hubs_today();
	if ( ! empty( $dates['listing_date'] ) && $today >= $dates['listing_date'] ) {
		return 'listed';
	}
	if ( ! empty( $dates['allotment_date'] ) && $today >= $dates['allotment_date'] ) {
		return 'allotted';
	}
	if ( ! empty( $dates['close_date'] ) && $today > $dates['close_date'] ) {
		return 'closed';
	}
	if ( ! empty( $dates['open_date'] ) && $today >= $dates['open_date'] ) {
		return 'open';
	}
	if ( ! empty( $dates['open_date'] ) ) {
		return 'upcoming';
	}
	return '';
}

function ipob_hubs_status_label( $s ) {
	$labels = array(
		'drhp'      => 'DRHP filed',
		'approved'  => 'SEBI approved',
		'upcoming'  => 'Upcoming',
		'open'      => 'Open for bidding',
		'closed'    => 'Bidding closed',
		'allotted'  => 'Allotment finalised',
		'listed'    => 'Listed',
		'withdrawn' => 'Withdrawn',
	);
	return $labels[ $s ] ?? '';
}

function ipob_hubs_date_label( $key ) {
	$labels = array(
		'open_date'      => 'Opens',
		'close_date'     => 'Closes',
		'allotment_date' => 'Allotment',
		'refund_date'    => 'Refunds',
		'listing_date'   => 'Listing',
	);
	return $labels[ $key ];
}

/** Everything an IPO hub template needs. */
function ipob_hubs_ipo_view( $term ) {
	$meta   = ipob_hubs_term_meta( $term );
	$api    = ipob_hubs_ipo_record( $term );
	$rec    = $api['record'] ?: array();
	$source = 'IPO Bulletin API (api.ipobulletin.com)';

	// Dates: API (confirmed) first, editor-set term meta as fallback.
	$dates           = array();
	$confirmed_dates = false;
	foreach ( IPOB_HUBS_DATE_KEYS as $k ) {
		if ( ! empty( $rec[ $k ] ) ) {
			$dates[ $k ]     = $rec[ $k ];
			$confirmed_dates = true;
		} elseif ( $meta[ $k ] ) {
			$dates[ $k ] = $meta[ $k ];
		}
	}

	$board  = $meta['board'] ?: ( $rec['board'] ?? '' );
	$status = ipob_hubs_status( $meta['status'], $dates );
	$blocks = array();

	if ( isset( $rec['price_low'], $rec['price_high'], $rec['lot_size'] ) ) {
		$blocks['price'] = array(
			'price_low'  => $rec['price_low'],
			'price_high' => $rec['price_high'],
			'lot_size'   => (int) $rec['lot_size'],
			'as_of'      => $api['as_of'],
			'source'     => $source,
		);
	}

	$gmp = ipob_hubs_gmp_trend( $term );
	if ( $gmp['rows'] ) {
		$blocks['gmp'] = array( 'rows' => $gmp['rows'], 'as_of' => $gmp['as_of'], 'source' => $source );
	}

	$sub = ipob_hubs_subscription( $term );
	if ( $sub['rows'] ) {
		$blocks['subscription'] = array( 'rows' => $sub['rows'], 'as_of' => $sub['as_of'], 'source' => $source );
	}

	if ( isset( $rec['issue_price'], $rec['listing_price'] ) && ! empty( $rec['listing_date'] ) && $rec['issue_price'] > 0 ) {
		$blocks['listing'] = array(
			'issue_price'   => $rec['issue_price'],
			'listing_price' => $rec['listing_price'],
			'gain_pct'      => ( $rec['listing_price'] - $rec['issue_price'] ) / $rec['issue_price'] * 100,
			'listing_date'  => $rec['listing_date'],
			'allotment'     => is_string( $rec['retail_allotment_ratio'] ?? null ) ? $rec['retail_allotment_ratio'] : '',
			'as_of'         => $api['as_of'],
			'source'        => $source,
		);
	}

	$posts      = ipob_hubs_term_posts( $term );
	$stock_term = null;
	if ( $meta['linked_stock_term'] && in_array( $status, array( 'listed' ), true ) ) {
		$t          = get_term_by( 'slug', $meta['linked_stock_term'], 'ipob_stock' );
		$stock_term = $t && ! is_wp_error( $t ) ? $t : null;
	}

	return array(
		'term'            => $term,
		'name'            => $term->name,
		'meta'            => $meta,
		'board'           => $board,
		'status'          => $status,
		'dates'           => $dates,
		'confirmed_dates' => $confirmed_dates,
		'blocks'          => $blocks,
		'intro'           => ipob_hubs_ipo_intro( $term->name, $board, $dates, $confirmed_dates, $blocks ),
		'posts'           => $posts,
		'latest'          => array_slice( array_reverse( $posts ), 0, 5 ),
		'stock_term'      => $stock_term,
		// N27 §3: Hub is indexable if it has name, status from dates, price band or dates, or About block; noindex only when both dates and price band are missing
		'indexable'       => ! empty( $term->name ) && ( $confirmed_dates || ! empty( $blocks['price']['price_high'] ) || ! empty( $meta['price_band'] ) || ! empty( $meta['company_profile'] ) || ! empty( $meta['about'] ) || ! empty( $blocks['overview'] ) ),
	);
}

/** 1-2 factual sentences from API fields only; '' when there is nothing confirmed to say. */
function ipob_hubs_ipo_intro( $name, $board, $dates, $confirmed, $blocks ) {
	if ( ! $confirmed ) {
		return '';
	}
	$parts = array();
	$kind  = 'sme' === $board ? 'an SME' : ( 'mainboard' === $board ? 'a mainboard' : 'an' );
	$today = ipob_hubs_today();
	if ( ! empty( $dates['open_date'] ) && ! empty( $dates['close_date'] ) ) {
		$open  = wp_date( 'j M Y', strtotime( $dates['open_date'] ) );
		$close = wp_date( 'j M Y', strtotime( $dates['close_date'] ) );
		$verb  = $today > $dates['close_date'] ? 'was open for bidding' : 'is open for bidding';
		if ( $today < $dates['open_date'] ) {
			$verb = 'opens for bidding';
		}
		$parts[] = sprintf( '%s is %s IPO that %s from %s to %s.', $name, $kind, $verb, $open, $close );
	}
	if ( isset( $blocks['price'] ) ) {
		$p       = $blocks['price'];
		$parts[] = sprintf(
			'The price band is ₹%s–₹%s per share, with a minimum bid of %d shares.',
			number_format_i18n( $p['price_low'] ),
			number_format_i18n( $p['price_high'] ),
			$p['lot_size']
		);
	}
	return implode( ' ', array_slice( $parts, 0, 2 ) );
}

/** Stock / index hub: posts plus, for stocks, the IPO hub(s) that listed as this stock. */
function ipob_hubs_simple_view( $term ) {
	$posts     = ipob_hubs_term_posts( $term );
	$ipo_terms = array();
	if ( 'ipob_stock' === $term->taxonomy ) {
		$found = get_terms(
			array(
				'taxonomy'   => 'ipob_ipo',
				'hide_empty' => false,
				'meta_query' => array( array( 'key' => 'linked_stock_term', 'value' => $term->slug ) ),
			)
		);
		$ipo_terms = is_wp_error( $found ) ? array() : $found;
	}
	$is_index = 'ipob_index' === $term->taxonomy;
	return array(
		'term'         => $term,
		'name'         => $term->name,
		'meta'         => ipob_hubs_term_meta( $term ),
		'posts'        => $posts,
		'ipo_terms'    => $ipo_terms,
		'sector'       => $is_index ? '' : (string) get_term_meta( $term->term_id, 'sector', true ),
		'indices'      => $is_index ? array() : ipob_hubs_stock_indices( $term ),
		'constituents' => $is_index ? ipob_hubs_index_constituents( $term ) : array(),
		'const_as_of'  => $is_index ? (string) get_term_meta( $term->term_id, 'constituents_as_of', true ) : '',
		'const_source' => $is_index ? (string) get_term_meta( $term->term_id, 'constituents_source', true ) : '',
		'indexable'    => $is_index ? ( count( $posts ) >= 1 && ! empty( $meta['symbol'] ) ) : ( count( $posts ) >= 2 && ( ! empty( $meta['nse_symbol'] ) || ! empty( $meta['bse_code'] ) ) ),
	);
}
