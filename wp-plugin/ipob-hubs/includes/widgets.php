<?php
/**
 * IPO Bulletin Widgets (N37)
 * Implements [ipob_gmp_table] and [ipob_ipo_list] shortcodes with live API data.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Register widget assets.
 */
add_action( 'wp_enqueue_scripts', function () {
	wp_register_style(
		'ipob-widgets',
		plugins_url( 'assets/widgets.css', dirname( __FILE__ ) ),
		array(),
		IPOB_HUBS_VERSION
	);
} );

/**
 * Format numbers using standard Indian currency notation (₹1,50,000).
 */
function ipob_hubs_format_inr( $amount, $decimals = 0 ) {
	if ( null === $amount || '' === $amount || ! is_numeric( $amount ) ) {
		return '—';
	}
	$is_neg = (float) $amount < 0;
	$abs = abs( (float) $amount );
	$int_part = (int) floor( $abs );
	$frac_part = '';
	if ( $decimals > 0 ) {
		$frac = round( $abs - $int_part, $decimals );
		$frac_str = substr( sprintf( '%.' . $decimals . 'f', $frac ), 2 );
		$frac_part = '.' . $frac_str;
	}

	$str = (string) $int_part;
	if ( strlen( $str ) > 3 ) {
		$last3 = substr( $str, -3 );
		$rest = substr( $str, 0, -3 );
		$pairs = array();
		while ( strlen( $rest ) > 2 ) {
			array_unshift( $pairs, substr( $rest, -2 ) );
			$rest = substr( $rest, 0, -2 );
		}
		if ( strlen( $rest ) > 0 ) {
			array_unshift( $pairs, $rest );
		}
		$formatted = implode( ',', $pairs ) . ',' . $last3;
	} else {
		$formatted = $str;
	}

	$sign = $is_neg ? '-' : '';
	return $sign . '₹' . $formatted . $frac_part;
}

/**
 * Format price band.
 */
function ipob_hubs_format_widget_price_band( $low, $high ) {
	$low_num = ( null !== $low && '' !== $low && is_numeric( $low ) ) ? (float) $low : null;
	$high_num = ( null !== $high && '' !== $high && is_numeric( $high ) ) ? (float) $high : null;

	if ( null !== $low_num && null !== $high_num ) {
		if ( $low_num === $high_num || $high_num <= 0 ) {
			return ipob_hubs_format_inr( $low_num );
		}
		return ipob_hubs_format_inr( $low_num ) . ' to ' . ipob_hubs_format_inr( $high_num );
	}
	if ( null !== $high_num && $high_num > 0 ) {
		return ipob_hubs_format_inr( $high_num );
	}
	if ( null !== $low_num && $low_num > 0 ) {
		return ipob_hubs_format_inr( $low_num );
	}
	return '—';
}

/**
 * Normalise string for name/base matching.
 */
function ipob_hubs_widget_clean_name( $name ) {
	$s = strtolower( (string) $name );
	$s = str_replace( '&', ' and ', $s );
	$s = preg_replace( '/\b(limited|ltd|private|pvt|the|ipo|sme|india|and|of|for|in)\b/', ' ', $s );
	return preg_replace( '/[^a-z0-9]+/', '', $s );
}

/**
 * Detect test/duplicate rows like "Maxwell Engineering Open" when a base row exists.
 */
function ipob_hubs_is_duplicate_test_row( $name, $all_clean_names ) {
	if ( empty( $name ) ) {
		return true;
	}
	if ( preg_match( '/\b(open|upcoming|test|sample|dummy|closed)\s*$/i', trim( $name ), $m ) ) {
		$base = preg_replace( '/\b(open|upcoming|test|sample|dummy|closed)\s*$/i', '', trim( $name ) );
		$clean_base = ipob_hubs_widget_clean_name( $base );
		if ( '' !== $clean_base && in_array( $clean_base, $all_clean_names, true ) ) {
			return true;
		}
	}
	return false;
}

/**
 * Resolve link to company page if one exists.
 */
function ipob_hubs_widget_company_link( $name, $slug ) {
	$slug = trim( (string) $slug );
	$candidates = array_unique( array_filter( array( $slug, preg_replace( '/-ipo$/', '', $slug ), $slug . '-ipo' ) ) );

	$alias_map = array(
		'edelalts-ipo'                  => 'eaaa-india-alternatives',
		'edelalts'                      => 'eaaa-india-alternatives',
		'eaaa-india-alternatives-ipo'   => 'eaaa-india-alternatives',
		'tonbo-imaging-ipo'             => 'tonbo-imaging-india',
		'tonbo-imaging'                 => 'tonbo-imaging-india',
		'zetwerk-ipo'                   => 'zetwerk-manufacturing-businesses',
		'zetwerk'                       => 'zetwerk-manufacturing-businesses',
		'zetwerk-manufacturing-ipo'     => 'zetwerk-manufacturing-businesses',
		'paras-healthcare-ipo'          => 'paras-healthcare',
		'paras-healthcare'              => 'paras-healthcare',
		'sahajanand-medical-ipo'        => 'sahajanand-medical-technologies',
		'bonfiglioli-transmissions-ipo' => 'bonfiglioli-transmissions-closed',
		'jio-platforms-ipo'             => 'jio-platform',
		'jio-platforms'                 => 'jio-platform',
		'reliance-jio-platforms-ipo'    => 'jio-platform',
		'ravita-engg-ipo'               => 'ravita-engineering-services',
		'ravita-engg-nse-sme-ipo'       => 'ravita-engineering-services',
		'hd-fire-protect-ipo'           => 'hd-fire-protect-closed',
		'nse-ipo'                       => 'national-stock-exchange-of-india',
		'national-stock-exchange-ipo'   => 'national-stock-exchange-of-india',
	);

	foreach ( $candidates as $c ) {
		if ( isset( $alias_map[ $c ] ) ) {
			$candidates[] = $alias_map[ $c ];
		}
	}
	$candidates = array_unique( $candidates );

	if ( function_exists( 'term_exists' ) ) {
		foreach ( $candidates as $c ) {
			$term = term_exists( $c, 'ipob_ipo' );
			if ( $term ) {
				$link = get_term_link( is_array( $term ) ? (int) $term['term_id'] : (int) $term, 'ipob_ipo' );
				if ( ! is_wp_error( $link ) && ! empty( $link ) ) {
					return $link;
				}
			}
		}
	}

	return '';
}

/**
 * Format IST date safely using the theme/plugin helper without double-offsetting.
 */
function ipob_hubs_widget_format_ist( $date_str ) {
	if ( empty( $date_str ) ) {
		return '—';
	}
	$unix = strtotime( $date_str );
	if ( ! $unix || $unix <= 0 ) {
		return (string) $date_str;
	}
	if ( function_exists( 'ipob_hubs_ist' ) ) {
		return ipob_hubs_ist( $unix );
	}
	if ( function_exists( 'wp_date' ) ) {
		return wp_date( 'j M Y, g:i A', $unix, new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST';
	}
	return gmdate( 'j M Y, g:i A', $unix + ( 5.5 * 3600 ) ) . ' IST';
}

/**
 * Render fail-open message box.
 */
function ipob_hubs_widget_fallback_box() {
	return '<div class="ipob-widget-container ipob-widget-fallback">' .
		'<p style="margin:0;">Grey market and IPO data updating. Please refresh in a moment.</p>' .
		'</div>';
}

/**
 * [ipob_gmp_table] Shortcode
 * Attributes:
 *   status="bidding,upcoming" (or "all", "bidding", "upcoming", "closed")
 *   limit="10"
 *   type="all|mainboard|sme"
 */
function ipob_shortcode_gmp_table( $atts = array() ) {
	wp_enqueue_style( 'ipob-widgets' );

	$a = shortcode_atts( array(
		'status' => 'bidding,upcoming',
		'limit'  => 10,
		'type'   => 'all',
	), $atts, 'ipob_gmp_table' );

	$limit = max( 1, (int) $a['limit'] );
	$type_filter = strtolower( trim( (string) $a['type'] ) );

	$statuses_req = array_map( 'trim', explode( ',', strtolower( (string) $a['status'] ) ) );
	$match_all_statuses = in_array( 'all', $statuses_req, true );

	// Fetch via cached api client
	$res = ipob_hubs_api_get( '/api/v1/gmp' );
	if ( empty( $res ) || ! is_array( $res ) || empty( $res['data'] ) ) {
		return ipob_hubs_widget_fallback_box();
	}

	$payload = $res['data'];
	$raw_rows = array();
	$api_disclaimer = '';

	if ( isset( $payload['data'] ) && is_array( $payload['data'] ) ) {
		$raw_rows = $payload['data'];
		if ( ! empty( $payload['disclaimer'] ) ) {
			$api_disclaimer = (string) $payload['disclaimer'];
		}
	} elseif ( is_array( $payload ) ) {
		$raw_rows = $payload;
		if ( ! empty( $payload['disclaimer'] ) ) {
			$api_disclaimer = (string) $payload['disclaimer'];
		}
	}

	if ( empty( $api_disclaimer ) && isset( $res['data']['disclaimer'] ) && ! empty( $res['data']['disclaimer'] ) ) {
		$api_disclaimer = (string) $res['data']['disclaimer'];
	}

	// Use the API's own exact disclaimer text from /api/v1/gmp (not custom wording)
	if ( empty( $api_disclaimer ) ) {
		$api_disclaimer = 'Grey Market Premium (GMP) is unofficial, unregulated and not endorsed by SEBI or the exchanges. It is shown for information only, reflects reports from third-party sources, and is not a recommendation to buy, sell or apply. Listing prices can differ materially from GMP.';
	}

	if ( empty( $raw_rows ) ) {
		return ipob_hubs_widget_fallback_box();
	}

	// Index canonical clean names to filter out test duplicate rows
	$all_clean = array();
	foreach ( $raw_rows as $r ) {
		$name = $r['ipo_name'] ?? ( $r['name'] ?? '' );
		if ( ! preg_match( '/\b(open|upcoming|test|sample|dummy|closed)\s*$/i', trim( $name ) ) ) {
			$c = ipob_hubs_widget_clean_name( $name );
			if ( '' !== $c ) {
				$all_clean[] = $c;
			}
		}
	}
	$all_clean = array_unique( $all_clean );

	$now_ts = time();
	$filtered_rows = array();

	foreach ( $raw_rows as $r ) {
		if ( ! is_array( $r ) ) {
			continue;
		}

		$name = trim( (string) ( $r['ipo_name'] ?? ( $r['name'] ?? '' ) ) );
		$gmp  = $r['gmp'] ?? null;
		$last_updated = $r['last_updated'] ?? null;

		// Skip rows with null last_updated or null gmp
		if ( null === $last_updated || '' === trim( (string) $last_updated ) || null === $gmp ) {
			continue;
		}

		// Skip duplicate test-like rows
		if ( ipob_hubs_is_duplicate_test_row( $name, $all_clean ) ) {
			continue;
		}

		// Type filter
		$row_type = strtolower( trim( (string) ( $r['issue_type'] ?? '' ) ) );
		if ( 'all' !== $type_filter && '' !== $row_type && $row_type !== $type_filter ) {
			continue;
		}

		// Status filter
		$row_status = strtolower( trim( (string) ( $r['status'] ?? '' ) ) );
		if ( ! $match_all_statuses ) {
			$status_match = false;
			foreach ( $statuses_req as $req_st ) {
				if ( $req_st === $row_status ) {
					$status_match = true;
					break;
				}
				if ( ( 'bidding' === $req_st || 'open' === $req_st ) && in_array( $row_status, array( 'bidding', 'open', 'live' ), true ) ) {
					$status_match = true;
					break;
				}
			}
			if ( ! $status_match ) {
				continue;
			}
		}

		$filtered_rows[] = $r;
	}

	if ( empty( $filtered_rows ) ) {
		return ipob_hubs_widget_fallback_box();
	}

	$display_rows = array_slice( $filtered_rows, 0, $limit );

	// Find the newest timestamp among shown rows to determine overall staleness
	$max_updated_ts = 0;
	foreach ( $display_rows as $row ) {
		$u_str = (string) ( $row['last_updated'] ?? '' );
		if ( '' !== $u_str ) {
			$u_ts = strtotime( $u_str );
			if ( $u_ts && $u_ts > $max_updated_ts ) {
				$max_updated_ts = $u_ts;
			}
		}
	}

	$is_overall_stale = ( $max_updated_ts > 0 && ( $now_ts - $max_updated_ts ) > 86400 );
	$overall_date_str = $max_updated_ts > 0
		? ( function_exists( 'wp_date' )
			? wp_date( 'j M Y', $max_updated_ts, new DateTimeZone( 'Asia/Kolkata' ) )
			: gmdate( 'j M Y', $max_updated_ts + ( 5.5 * 3600 ) ) )
		: '';

	ob_start();
	?>
	<div class="ipob-widget-container ipob-widget-gmp">
		<div class="ipob-widget-wrap">
			<div class="ipob-widget-header">
				<h3 class="ipob-widget-title">Live Grey Market Premium (GMP)</h3>
				<?php if ( $is_overall_stale && ! empty( $overall_date_str ) ) : ?>
					<span class="ipob-badge ipob-badge-not-live">Not live — last update <?php echo esc_html( $overall_date_str ); ?></span>
				<?php else : ?>
					<span class="ipob-badge ipob-badge-bidding">Real-time Updates</span>
				<?php endif; ?>
			</div>
			<div style="overflow-x:auto;">
				<table class="ipob-widget-table">
					<thead>
						<tr>
							<th>IPO</th>
							<th class="ipob-col-type">Type</th>
							<th>Price Band</th>
							<th class="tnum">GMP (₹)</th>
							<th class="tnum">GMP %</th>
							<th class="tnum">Est. Listing</th>
							<th class="tnum ipob-col-sub">Subscribed</th>
							<th class="ipob-col-updated">Updated (IST)</th>
						</tr>
					</thead>
					<tbody>
						<?php foreach ( $display_rows as $row ) :
							$name = $row['ipo_name'] ?? ( $row['name'] ?? '' );
							$slug = $row['slug'] ?? '';
							$url  = ipob_hubs_widget_company_link( $name, $slug );
							$type = strtolower( (string) ( $row['issue_type'] ?? 'mainboard' ) );
							$type_label = ( 'sme' === $type ) ? 'SME' : 'Mainboard';

							$band = ipob_hubs_format_widget_price_band( $row['price_band_low'] ?? null, $row['price_band_high'] ?? null );

							$gmp_val = (float) ( $row['gmp'] ?? 0 );
							$gmp_sign = $gmp_val > 0 ? '+' : ( $gmp_val < 0 ? '-' : '' );
							$gmp_class = $gmp_val > 0 ? 'ipob-gmp-pos' : ( $gmp_val < 0 ? 'ipob-gmp-neg' : 'ipob-gmp-zero' );
							$gmp_disp = $gmp_sign . ipob_hubs_format_inr( abs( $gmp_val ) );

							$gmp_pct = $row['gmp_pct'] ?? null;
							$pct_disp = '—';
							if ( null !== $gmp_pct && '' !== $gmp_pct && is_numeric( $gmp_pct ) ) {
								$pct_val = (float) $gmp_pct;
								$pct_sign = $pct_val > 0 ? '+' : '';
								$pct_disp = $pct_sign . number_format( $pct_val, 1 ) . '%';
							}

							$est = $row['estimated_listing'] ?? null;
							$est_disp = ( null !== $est && '' !== $est && is_numeric( $est ) ) ? ipob_hubs_format_inr( $est ) : '—';

							$sub = $row['subscribed_times'] ?? null;
							$sub_disp = ( null !== $sub && '' !== $sub && is_numeric( $sub ) && (float) $sub > 0 ) ? number_format( (float) $sub, 2 ) . 'x' : '—';

							$updated_str = (string) ( $row['last_updated'] ?? '' );
							$updated_ts  = strtotime( $updated_str );
							$is_stale    = ( $updated_ts && ( $now_ts - $updated_ts ) > 86400 );
							$updated_disp= ipob_hubs_widget_format_ist( $updated_str );
							$row_classes = $is_stale ? 'ipob-row-stale' : '';
						?>
						<tr class="<?php echo esc_attr( $row_classes ); ?>">
							<td>
								<div class="ipob-ipo-name-cell">
									<?php if ( ! empty( $url ) ) : ?>
										<a href="<?php echo esc_url( $url ); ?>"><?php echo esc_html( $name ); ?></a>
									<?php else : ?>
										<span style="font-weight:600;"><?php echo esc_html( $name ); ?></span>
									<?php endif; ?>
									<?php if ( $is_stale ) : ?>
										<span class="ipob-stale-badge" title="Updated more than 24 hours ago">Stale</span>
									<?php endif; ?>
								</div>
							</td>
							<td class="ipob-col-type">
								<span class="ipob-badge ipob-badge-<?php echo esc_attr( $type ); ?>">
									<?php echo esc_html( $type_label ); ?>
								</span>
							</td>
							<td><?php echo esc_html( $band ); ?></td>
							<td class="tnum <?php echo esc_attr( $gmp_class ); ?>"><?php echo esc_html( $gmp_disp ); ?></td>
							<td class="tnum <?php echo esc_attr( $gmp_class ); ?>"><?php echo esc_html( $pct_disp ); ?></td>
							<td class="tnum"><?php echo esc_html( $est_disp ); ?></td>
							<td class="tnum ipob-col-sub"><?php echo esc_html( $sub_disp ); ?></td>
							<td class="ipob-col-updated" style="font-size:12px; color:#64748b;"><?php echo esc_html( $updated_disp ); ?></td>
						</tr>
						<?php endforeach; ?>
					</tbody>
				</table>
			</div>
			<p class="ipob-widget-disclaimer"><?php echo esc_html( $api_disclaimer ); ?></p>
		</div>
	</div>
	<?php
	return ob_get_clean();
}
add_shortcode( 'ipob_gmp_table', 'ipob_shortcode_gmp_table' );

/**
 * [ipob_ipo_list] Shortcode
 * Attributes:
 *   status="upcoming|bidding|closed|all"
 *   type="all|mainboard|sme"
 *   limit="20"
 */
function ipob_shortcode_ipo_list( $atts = array() ) {
	wp_enqueue_style( 'ipob-widgets' );

	$a = shortcode_atts( array(
		'status' => 'upcoming',
		'type'   => 'all',
		'limit'  => 20,
	), $atts, 'ipob_ipo_list' );

	$limit = max( 1, (int) $a['limit'] );
	$type_filter = strtolower( trim( (string) $a['type'] ) );

	$statuses_req = array_map( 'trim', explode( ',', strtolower( (string) $a['status'] ) ) );
	$match_all_statuses = in_array( 'all', $statuses_req, true );

	$res = ipob_hubs_api_get( '/api/v1/ipos' );
	if ( empty( $res ) || ! is_array( $res ) || empty( $res['data'] ) ) {
		return ipob_hubs_widget_fallback_box();
	}

	$payload = $res['data'];
	$raw_rows = array();
	if ( isset( $payload['data'] ) && is_array( $payload['data'] ) ) {
		$raw_rows = $payload['data'];
	} elseif ( is_array( $payload ) ) {
		$raw_rows = $payload;
	}

	if ( empty( $raw_rows ) ) {
		return ipob_hubs_widget_fallback_box();
	}

	// Index clean base names
	$all_clean = array();
	foreach ( $raw_rows as $r ) {
		$name = $r['ipo_name'] ?? ( $r['name'] ?? '' );
		if ( ! preg_match( '/\b(open|upcoming|test|sample|dummy|closed)\s*$/i', trim( $name ) ) ) {
			$c = ipob_hubs_widget_clean_name( $name );
			if ( '' !== $c ) {
				$all_clean[] = $c;
			}
		}
	}
	$all_clean = array_unique( $all_clean );

	$filtered_rows = array();
	foreach ( $raw_rows as $r ) {
		if ( ! is_array( $r ) ) {
			continue;
		}

		$name = trim( (string) ( $r['ipo_name'] ?? ( $r['name'] ?? '' ) ) );
		if ( empty( $name ) || ipob_hubs_is_duplicate_test_row( $name, $all_clean ) ) {
			continue;
		}

		// Type filter
		$row_type = strtolower( trim( (string) ( $r['issue_type'] ?? '' ) ) );
		if ( 'all' !== $type_filter && '' !== $row_type && $row_type !== $type_filter ) {
			continue;
		}

		// Status filter
		$row_status = strtolower( trim( (string) ( $r['status'] ?? '' ) ) );
		if ( ! $match_all_statuses ) {
			$status_match = false;
			foreach ( $statuses_req as $req_st ) {
				if ( $req_st === $row_status ) {
					$status_match = true;
					break;
				}
				if ( ( 'bidding' === $req_st || 'open' === $req_st ) && in_array( $row_status, array( 'bidding', 'open', 'live' ), true ) ) {
					$status_match = true;
					break;
				}
			}
			if ( ! $status_match ) {
				continue;
			}
		}

		$filtered_rows[] = $r;
	}

	if ( empty( $filtered_rows ) ) {
		return ipob_hubs_widget_fallback_box();
	}

	$display_rows = array_slice( $filtered_rows, 0, $limit );

	ob_start();
	?>
	<div class="ipob-widget-container ipob-widget-ipos">
		<div class="ipob-widget-wrap">
			<div class="ipob-widget-header">
				<h3 class="ipob-widget-title">Public Issue Pipeline</h3>
				<span class="ipob-badge ipob-badge-mainboard"><?php echo esc_html( count( $display_rows ) ); ?> Issues</span>
			</div>
			<div style="overflow-x:auto;">
				<table class="ipob-widget-table">
					<thead>
						<tr>
							<th>IPO</th>
							<th class="ipob-col-type">Type</th>
							<th class="ipob-col-exchange">Exchange</th>
							<th>Price Band</th>
							<th class="tnum">Issue Size</th>
							<th>Dates</th>
							<th>Status</th>
						</tr>
					</thead>
					<tbody>
						<?php foreach ( $display_rows as $row ) :
							$name = $row['ipo_name'] ?? ( $row['name'] ?? '' );
							$slug = $row['slug'] ?? '';
							$url  = ipob_hubs_widget_company_link( $name, $slug );
							$type = strtolower( (string) ( $row['issue_type'] ?? 'mainboard' ) );
							$type_label = ( 'sme' === $type ) ? 'SME' : 'Mainboard';
							$exchange   = strtoupper( (string) ( $row['exchange'] ?? 'NSE' ) );

							$band = ipob_hubs_format_widget_price_band( $row['price_band_low'] ?? null, $row['price_band_high'] ?? null );

							$cr = $row['issue_size_cr'] ?? null;
							$size_disp = ( null !== $cr && '' !== $cr && is_numeric( $cr ) && (float) $cr > 0 ) ? ( ipob_hubs_format_inr( $cr, 1 ) . ' Cr' ) : '—';

							$op = ! empty( $row['open_date'] ) ? substr( (string) $row['open_date'], 0, 10 ) : '';
							$cl = ! empty( $row['close_date'] ) ? substr( (string) $row['close_date'], 0, 10 ) : '';
							$dates_disp = ( $op && $cl ) ? ( date( 'j M', strtotime( $op ) ) . ' - ' . date( 'j M Y', strtotime( $cl ) ) ) : ( $op ? date( 'j M Y', strtotime( $op ) ) : 'Awaited' );

							$status_slug = strtolower( (string) ( $row['status'] ?? 'upcoming' ) );
							$status_label = ucfirst( $status_slug );
							if ( in_array( $status_slug, array( 'bidding', 'open', 'live' ), true ) ) {
								$status_label = 'Open';
								$status_slug  = 'open';
							}
						?>
						<tr>
							<td>
								<div class="ipob-ipo-name-cell">
									<?php if ( ! empty( $url ) ) : ?>
										<a href="<?php echo esc_url( $url ); ?>"><?php echo esc_html( $name ); ?></a>
									<?php else : ?>
										<span style="font-weight:600;"><?php echo esc_html( $name ); ?></span>
									<?php endif; ?>
								</div>
							</td>
							<td class="ipob-col-type">
								<span class="ipob-badge ipob-badge-<?php echo esc_attr( $type ); ?>">
									<?php echo esc_html( $type_label ); ?>
								</span>
							</td>
							<td class="ipob-col-exchange" style="font-size:12px; color:#64748b;"><?php echo esc_html( $exchange ); ?></td>
							<td><?php echo esc_html( $band ); ?></td>
							<td class="tnum"><?php echo esc_html( $size_disp ); ?></td>
							<td style="font-size:13px; color:#475569;"><?php echo esc_html( $dates_disp ); ?></td>
							<td>
								<span class="ipob-badge ipob-badge-<?php echo esc_attr( $status_slug ); ?>">
									<?php echo esc_html( $status_label ); ?>
								</span>
							</td>
						</tr>
						<?php endforeach; ?>
					</tbody>
				</table>
			</div>
		</div>
	</div>
	<?php
	return ob_get_clean();
}
add_shortcode( 'ipob_ipo_list', 'ipob_shortcode_ipo_list' );
