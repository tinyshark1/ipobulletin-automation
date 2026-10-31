<?php
/**
 * Read-only client for api.ipobulletin.com. Hub data comes only from here.
 *
 * Every response is cached (transient, IPOB_HUBS_CACHE_TTL, default 15 min), failures included, so a
 * hub page never waits on a slow API more than once per cache period. Any failure or missing field
 * simply means the corresponding hub block is not shown.
 *
 * Endpoint paths other than /api/v1/ipos/upcoming are not documented to this plugin; candidates are
 * listed below and can be replaced with the filters `ipob_hubs_ipo_list_endpoints`,
 * `ipob_hubs_gmp_endpoints` and `ipob_hubs_subscription_endpoints`. Placeholders: {name}, {slug},
 * {isin}, {symbol} (URL-encoded).
 */

defined( 'ABSPATH' ) || exit;

function ipob_hubs_api_base() {
	return rtrim( defined( 'IPOB_API_URL' ) ? IPOB_API_URL : 'https://api.ipobulletin.com', '/' );
}

/**
 * GET a path, JSON-decoded, cached. Returns array( 'data' => mixed|null, 'fetched' => unix time ).
 */
function ipob_hubs_api_get( $path, $ttl = null ) {
	if ( null === $ttl ) {
		if ( in_array( $path, array( '/api/v1/gmp', '/api/v1/ipos' ), true ) ) {
			$ttl = (int) apply_filters( 'ipob_hubs_widget_ttl', 120, $path );
		} else {
			$ttl = defined( 'IPOB_HUBS_CACHE_TTL' ) ? (int) IPOB_HUBS_CACHE_TTL : 900;
		}
	}
	$key = 'ipob_hubs_api_' . md5( ipob_hubs_api_base() . $path );
	$hit = get_transient( $key );
	if ( is_array( $hit ) && array_key_exists( 'data', $hit ) ) {
		return $hit;
	}
	$headers = array( 'Accept' => 'application/json' );
	if ( defined( 'IPOB_API_KEY' ) && IPOB_API_KEY ) {
		$headers['X-API-Key'] = IPOB_API_KEY;
	}
	$resp = wp_remote_get(
		ipob_hubs_api_base() . $path,
		array( 'timeout' => 6, 'headers' => $headers, 'user-agent' => 'ipob-hubs/' . IPOB_HUBS_VERSION )
	);
	$data = null;
	if ( ! is_wp_error( $resp ) && 200 === (int) wp_remote_retrieve_response_code( $resp ) ) {
		$decoded = json_decode( wp_remote_retrieve_body( $resp ), true );
		$data    = is_array( $decoded ) ? $decoded : null;
	}
	$out = array( 'data' => $data, 'fetched' => time() );
	set_transient( $key, $out, $ttl );
	return $out;
}

/** Rows from {data|items|results|ipos: [...]} or a bare list, plus a payload-level timestamp. */
function ipob_hubs_api_rows( $payload ) {
	if ( ! is_array( $payload ) ) {
		return array( array(), null );
	}
	$ts = null;
	foreach ( array( 'as_of', 'generated_at', 'generatedAt', 'updated_at', 'last_updated' ) as $k ) {
		if ( ! empty( $payload[ $k ] ) && is_string( $payload[ $k ] ) ) {
			$ts = strtotime( $payload[ $k ] ) ?: null;
			break;
		}
	}
	if ( array_is_list_compat( $payload ) ) {
		return array( array_values( array_filter( $payload, 'is_array' ) ), $ts );
	}
	foreach ( array( 'data', 'items', 'results', 'ipos' ) as $k ) {
		if ( isset( $payload[ $k ] ) && is_array( $payload[ $k ] ) && array_is_list_compat( $payload[ $k ] ) ) {
			return array( array_values( array_filter( $payload[ $k ], 'is_array' ) ), $ts );
		}
	}
	return array( array( $payload ), $ts );   // a single object
}

function array_is_list_compat( $a ) {
	if ( function_exists( 'array_is_list' ) ) {
		return array_is_list( $a );
	}
	return array_keys( $a ) === range( 0, count( $a ) - 1 );
}

function ipob_hubs_first( $row, $keys ) {
	foreach ( (array) $keys as $k ) {
		if ( isset( $row[ $k ] ) && '' !== $row[ $k ] && null !== $row[ $k ] ) {
			return $row[ $k ];
		}
	}
	return null;
}

/** Number from 12, "12.5", "₹1,200", "3.2x"; null when missing or not numeric. */
function ipob_hubs_num( $v ) {
	if ( is_int( $v ) || is_float( $v ) ) {
		return (float) $v;
	}
	if ( is_string( $v ) && preg_match( '/-?\d[\d,]*(?:\.\d+)?/', $v, $m ) ) {
		return (float) str_replace( ',', '', $m[0] );
	}
	return null;
}

function ipob_hubs_date( $v ) {
	if ( ! is_string( $v ) || '' === trim( $v ) ) {
		return null;
	}
	$t = strtotime( substr( $v, 0, 10 ) );
	return $t ? gmdate( 'Y-m-d', $t ) : null;
}

/** Normalised company name for matching ("Oura Health Ltd IPO" -> "oura health"). */
function ipob_hubs_norm_name( $s ) {
	$s = strtolower( (string) $s );
	$s = preg_replace( '/\b(limited|ltd|ipo|private|pvt|the|sme|india)\b/', ' ', $s );
	return trim( preg_replace( '/[^a-z0-9]+/', ' ', $s ) );
}

/** Placeholder values for endpoint templates. */
function ipob_hubs_endpoint_vars( $term, $meta ) {
	$name = preg_replace( '/\s+IPO$/i', '', $term->name );
	return array(
		'{name}'   => rawurlencode( $name ),
		'{slug}'   => rawurlencode( preg_replace( '/-ipo$/', '', $term->slug ) ),
		'{isin}'   => rawurlencode( $meta['isin'] ),
		'{symbol}' => rawurlencode( $meta['nse_symbol'] ),
	);
}

function ipob_hubs_fill( $tpl, $vars ) {
	foreach ( $vars as $ph => $val ) {
		if ( false !== strpos( $tpl, $ph ) && '' === $val ) {
			return null;   // template needs a value we do not have
		}
	}
	return strtr( $tpl, $vars );
}

/** Does API row $row describe the IPO of $term? Match by ISIN, symbol, then normalised name. */
function ipob_hubs_row_matches( $row, $term, $meta ) {
	$isin = strtoupper( (string) ipob_hubs_first( $row, array( 'isin', 'ISIN' ) ) );
	if ( $meta['isin'] && $isin ) {
		return $isin === $meta['isin'];
	}
	$sym = strtoupper( (string) ipob_hubs_first( $row, array( 'nse_symbol', 'symbol', 'ticker' ) ) );
	if ( $meta['nse_symbol'] && $sym ) {
		return $sym === $meta['nse_symbol'];
	}
	$want = ipob_hubs_norm_name( $term->name );
	$have = ipob_hubs_norm_name( ipob_hubs_first( $row, array( 'ipo_name', 'name', 'company_name', 'companyName' ) ) );
	return '' !== $want && $want === $have;
}

/**
 * Core IPO record for a hub term: price band, lot size, dates, board, listing figures.
 * Returns array( 'record' => array|null, 'as_of' => unix|null ).
 */
function ipob_hubs_ipo_record( $term ) {
	$meta      = ipob_hubs_term_meta( $term );
	$endpoints = apply_filters(
		'ipob_hubs_ipo_list_endpoints',
		array( '/api/v1/ipos/upcoming', '/api/v1/ipos/listed', '/api/v1/ipos/recent', '/api/v1/ipos' )
	);
	foreach ( $endpoints as $path ) {
		$res              = ipob_hubs_api_get( $path );
		list( $rows, $ts ) = ipob_hubs_api_rows( $res['data'] );
		foreach ( $rows as $row ) {
			if ( ipob_hubs_row_matches( $row, $term, $meta ) ) {
				$band = isset( $row['price_band'] ) && is_array( $row['price_band'] ) ? $row['price_band'] : array();
				return array(
					'record' => array(
						'price_low'      => ipob_hubs_num( ipob_hubs_first( $row, array( 'price_band_low', 'price_low' ) ) ?? ( $band['min'] ?? null ) ),
						'price_high'     => ipob_hubs_num( ipob_hubs_first( $row, array( 'price_band_high', 'price_high', 'issue_price' ) ) ?? ( $band['max'] ?? null ) ),
						'lot_size'       => ipob_hubs_num( ipob_hubs_first( $row, array( 'lot_size', 'min_lot', 'market_lot' ) ) ),
						'open_date'      => ipob_hubs_date( ipob_hubs_first( $row, array( 'open_date', 'issue_open_date', 'openDate' ) ) ),
						'close_date'     => ipob_hubs_date( ipob_hubs_first( $row, array( 'close_date', 'issue_close_date', 'closeDate' ) ) ),
						'allotment_date' => ipob_hubs_date( ipob_hubs_first( $row, array( 'allotment_date', 'basis_of_allotment_date' ) ) ),
						'refund_date'    => ipob_hubs_date( ipob_hubs_first( $row, array( 'refund_date', 'refund_initiation_date' ) ) ),
						'listing_date'   => ipob_hubs_date( ipob_hubs_first( $row, array( 'listing_date', 'listingDate' ) ) ),
						'board'          => ipob_hubs_sanitize_board( (string) ipob_hubs_first( $row, array( 'board', 'segment', 'category' ) ) ),
						'issue_price'    => ipob_hubs_num( ipob_hubs_first( $row, array( 'final_issue_price', 'issue_price' ) ) ),
						'listing_price'  => ipob_hubs_num( ipob_hubs_first( $row, array( 'listing_price', 'listing_open_price' ) ) ),
						'retail_allotment_ratio' => ipob_hubs_first( $row, array( 'retail_allotment_ratio' ) ),
					),
					'as_of'  => ipob_hubs_row_time( $row ) ?? $ts ?? $res['fetched'],
				);
			}
		}
	}
	return array( 'record' => null, 'as_of' => null );
}

function ipob_hubs_row_time( $row ) {
	$v = ipob_hubs_first( $row, array( 'updated_at', 'as_of', 'last_updated', 'timestamp' ) );
	return is_string( $v ) ? ( strtotime( $v ) ?: null ) : null;
}

/** First endpoint (after placeholder fill) that returns rows. */
function ipob_hubs_first_rows( $templates, $term ) {
	$vars = ipob_hubs_endpoint_vars( $term, ipob_hubs_term_meta( $term ) );
	foreach ( $templates as $tpl ) {
		$path = ipob_hubs_fill( $tpl, $vars );
		if ( null === $path ) {
			continue;
		}
		$res              = ipob_hubs_api_get( $path );
		list( $rows, $ts ) = ipob_hubs_api_rows( $res['data'] );
		if ( $rows ) {
			return array( $rows, $ts ?? $res['fetched'] );
		}
	}
	return array( array(), null );
}

/** GMP trend: list of array( date, gmp ) sorted by date, plus as-of time. Unofficial data. */
function ipob_hubs_gmp_trend( $term ) {
	$tpls = apply_filters(
		'ipob_hubs_gmp_endpoints',
		array( '/api/v1/ipos/{slug}/gmp', '/api/v1/gmp?ipo={name}', '/api/v1/ipos/gmp?ipo_name={name}' )
	);
	list( $rows, $ts ) = ipob_hubs_first_rows( $tpls, $term );
	$out = array();
	foreach ( $rows as $r ) {
		$d = ipob_hubs_date( ipob_hubs_first( $r, array( 'date', 'as_of', 'recorded_on', 'updated_at' ) ) );
		$g = ipob_hubs_num( ipob_hubs_first( $r, array( 'gmp', 'gmp_value', 'value' ) ) );
		if ( $d && null !== $g ) {
			$out[ $d ] = $g;
		}
	}
	ksort( $out );
	$list = array();
	foreach ( $out as $d => $g ) {
		$list[] = array( 'date' => $d, 'gmp' => $g );
	}
	return array( 'rows' => $list, 'as_of' => $list ? $ts : null );
}

/** Day-wise subscription rows (day, qib, nii, retail, total); rows missing any figure are dropped. */
function ipob_hubs_subscription( $term ) {
	$tpls = apply_filters(
		'ipob_hubs_subscription_endpoints',
		array(
			'/api/v1/ipos/subscription?ipo_name={name}',
			'/api/v1/ipos/subscription?name={name}',
			'/api/v1/ipos/subscription?symbol={symbol}',
			'/api/v1/ipos/{slug}/subscription',
		)
	);
	list( $rows, $ts ) = ipob_hubs_first_rows( $tpls, $term );
	$out = array();
	foreach ( $rows as $r ) {
		$s   = isset( $r['subscription'] ) && is_array( $r['subscription'] ) ? array_merge( $r, $r['subscription'] ) : $r;
		$row = array(
			'day'    => ipob_hubs_first( $s, array( 'day', 'day_number', 'date' ) ),
			'qib'    => ipob_hubs_num( ipob_hubs_first( $s, array( 'qib', 'qib_x' ) ) ),
			'nii'    => ipob_hubs_num( ipob_hubs_first( $s, array( 'nii', 'hni', 'nii_x' ) ) ),
			'retail' => ipob_hubs_num( ipob_hubs_first( $s, array( 'retail', 'rii', 'retail_x' ) ) ),
			'total'  => ipob_hubs_num( ipob_hubs_first( $s, array( 'total', 'overall', 'times_subscribed' ) ) ),
		);
		if ( null !== $row['day'] && null !== $row['qib'] && null !== $row['nii'] && null !== $row['retail'] && null !== $row['total'] ) {
			$out[] = $row;
		}
	}
	return array( 'rows' => $out, 'as_of' => $out ? $ts : null );
}
