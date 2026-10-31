<?php
/**
 * Shortcodes for live GMP observations and IPO listing data.
 *
 * Provides:
 *   [ipob_gmp_table] - Latest GMP observations table (top 10 most recently updated)
 *   [ipob_ipo_list status="upcoming|open|all"] - Upcoming and open IPOs list
 */

defined( 'ABSPATH' ) || exit;

/**
 * Register shortcodes on init.
 */
add_action( 'init', 'ipob_hubs_register_shortcodes' );
function ipob_hubs_register_shortcodes() {
	add_shortcode( 'ipob_gmp_table', 'ipob_hubs_gmp_table_shortcode' );
	add_shortcode( 'ipob_ipo_list', 'ipob_hubs_ipo_list_shortcode' );
}

/**
 * Register frontend assets for shortcodes.
 */
add_action( 'wp_enqueue_scripts', 'ipob_hubs_shortcodes_assets' );
function ipob_hubs_shortcodes_assets() {
	wp_register_style(
		'ipob-hubs-shortcodes',
		IPOB_HUBS_URL . 'assets/shortcodes.css',
		array(),
		IPOB_HUBS_VERSION
	);
}

/**
 * Handler for [ipob_gmp_table]
 *
 * Displays top 10 most recently updated GMP observations.
 * Columns: IPO Name, Symbol, GMP (Rs), GMP (%), Last Updated.
 */
function ipob_hubs_gmp_table_shortcode( $atts = array() ) {
	if ( function_exists( 'wp_enqueue_style' ) ) {
		wp_enqueue_style( 'ipob-hubs-shortcodes' );
	}

	$atts = shortcode_atts(
		array(
			'limit' => 10,
		),
		$atts,
		'ipob_gmp_table'
	);

	$limit = max( 1, (int) $atts['limit'] );

	// Fetch cached GMP data (15-min transient cache)
	$res = ipob_hubs_api_get( '/api/v1/gmp' );
	if ( empty( $res ) || ! is_array( $res ) || empty( $res['data'] ) ) {
		return '<p class="ipob-shortcode-unavailable">' . esc_html__( 'GMP data unavailable. Please check again in a few minutes.', 'ipob-hubs' ) . '</p>';
	}

	list( $raw_rows, $payload_ts ) = ipob_hubs_api_rows( $res['data'] );
	if ( empty( $raw_rows ) ) {
		return '<p class="ipob-shortcode-unavailable">' . esc_html__( 'GMP data unavailable. Please check again in a few minutes.', 'ipob-hubs' ) . '</p>';
	}

	$as_of = $payload_ts ? $payload_ts : ( $res['fetched'] ?? time() );

	// Filter rows with valid GMP values and sort by last_updated descending
	$valid_rows = array();
	foreach ( $raw_rows as $row ) {
		if ( ! is_array( $row ) ) {
			continue;
		}
		$gmp = ipob_hubs_num( $row['gmp'] ?? null );
		if ( null === $gmp ) {
			continue; // skip rows without an actual GMP observation
		}

		$updated_str = ipob_hubs_first( $row, array( 'last_updated', 'updated_at', 'timestamp', 'date' ) );
		$row_ts = 0;
		if ( ! empty( $updated_str ) ) {
			$t = strtotime( (string) $updated_str );
			if ( $t ) {
				$row_ts = $t;
			}
		}
		$row['_sort_ts'] = $row_ts;
		$valid_rows[]    = $row;
	}

	if ( empty( $valid_rows ) ) {
		return '<p class="ipob-shortcode-unavailable">' . esc_html__( 'GMP data unavailable. Please check again in a few minutes.', 'ipob-hubs' ) . '</p>';
	}

	// Sort by last_updated descending (most recently updated first)
	usort( $valid_rows, function( $a, $b ) {
		return $b['_sort_ts'] <=> $a['_sort_ts'];
	} );

	// Slice top 10
	$rows = array_slice( $valid_rows, 0, $limit );

	ob_start();
	include IPOB_HUBS_DIR . 'templates/gmp-table.php';
	return ob_get_clean();
}

/**
 * Handler for [ipob_ipo_list]
 *
 * Displays upcoming and open IPOs.
 * Columns: Company Name, Symbol, ISIN, Status, Price Band, Issue Size.
 * Optional filter status="upcoming" or "open" (default: all).
 */
function ipob_hubs_ipo_list_shortcode( $atts = array() ) {
	if ( function_exists( 'wp_enqueue_style' ) ) {
		wp_enqueue_style( 'ipob-hubs-shortcodes' );
	}

	$atts = shortcode_atts(
		array(
			'status' => 'all',
			'limit'  => 0,
		),
		$atts,
		'ipob_ipo_list'
	);

	$filter_status = strtolower( trim( (string) $atts['status'] ) );
	$limit         = max( 0, (int) $atts['limit'] );

	// Fetch cached IPO list data (15-min transient cache)
	$res = ipob_hubs_api_get( '/api/v1/ipos' );
	if ( empty( $res ) || ! is_array( $res ) || empty( $res['data'] ) ) {
		return '<p class="ipob-shortcode-unavailable">' . esc_html__( 'IPO list data unavailable. Please check again in a few minutes.', 'ipob-hubs' ) . '</p>';
	}

	list( $raw_rows, $payload_ts ) = ipob_hubs_api_rows( $res['data'] );
	if ( empty( $raw_rows ) ) {
		return '<p class="ipob-shortcode-unavailable">' . esc_html__( 'IPO list data unavailable. Please check again in a few minutes.', 'ipob-hubs' ) . '</p>';
	}

	$as_of = $payload_ts ? $payload_ts : ( $res['fetched'] ?? time() );

	// Filter rows by status
	$filtered_rows = array();
	foreach ( $raw_rows as $row ) {
		if ( ! is_array( $row ) ) {
			continue;
		}

		$row_status = strtolower( trim( (string) ( $row['status'] ?? '' ) ) );

		if ( 'upcoming' === $filter_status ) {
			if ( 'upcoming' !== $row_status ) {
				continue;
			}
		} elseif ( 'open' === $filter_status ) {
			if ( ! in_array( $row_status, array( 'open', 'bidding', 'live' ), true ) ) {
				continue;
			}
		} elseif ( 'all' === $filter_status || '' === $filter_status ) {
			// Upcoming and open IPOs
			if ( ! in_array( $row_status, array( 'upcoming', 'open', 'bidding', 'live' ), true ) ) {
				continue;
			}
		} else {
			// Specific status passed by caller
			if ( $row_status !== $filter_status ) {
				continue;
			}
		}

		$filtered_rows[] = $row;
	}

	if ( empty( $filtered_rows ) ) {
		return '<p class="ipob-shortcode-empty">' . esc_html__( 'No IPOs found for the selected status.', 'ipob-hubs' ) . '</p>';
	}

	if ( $limit > 0 && count( $filtered_rows ) > $limit ) {
		$filtered_rows = array_slice( $filtered_rows, 0, $limit );
	}

	$rows = $filtered_rows;

	ob_start();
	include IPOB_HUBS_DIR . 'templates/ipo-list.php';
	return ob_get_clean();
}
