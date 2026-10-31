<?php
/**
 * Template Name: IPO GMP Updates
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$snapshot = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
$now = current_time( 'timestamp' );
$four_months_out = strtotime( '+4 months', $now );

// Open (always included) + Upcoming (within 4 months or unannounced)
$rows = array_values( array_filter( (array) $snapshot, function( $r ) use ( $four_months_out ) {
	$status = strtolower( $r['status'] ?? '' );
	if ( 'open' === $status ) return true;
	if ( 'upcoming' === $status ) {
		if ( empty( $r['open_date'] ) ) return true;
		$t = strtotime( $r['open_date'] );
		return ! $t || $t <= $four_months_out;
	}
	return false;
} ) );

// Fold in IPOs listed within the past 2 months
$seen = array();
foreach ( $rows as $r ) {
	$seen[ class_exists( 'IPOB_Data' ) ? IPOB_Data::normalize_name( $r['name'] ) : strtolower( $r['name'] ) ] = true;
}
$listed = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_calendar_data( 'listed' ) : array();
$two_months_ago = strtotime( '-90 days', $now );
foreach ( (array) $listed as $ipo ) {
	$d = $ipo['listingDate'] ?? '';
	if ( ! $d || strtotime( $d ) < $two_months_ago ) continue;
	$name = $ipo['companyName'] ?? ( $ipo['name'] ?? '' );
	if ( ! $name ) continue;
	$key = class_exists( 'IPOB_Data' ) ? IPOB_Data::normalize_name( $name ) : strtolower( $name );
	if ( isset( $seen[ $key ] ) ) continue;
	$seen[ $key ] = true;
	$rows[] = array(
		'name'         => $name,
		'board'        => $ipo['board'] ?? 'mainboard',
		'status'       => 'listed',
		'price_band'   => ! empty( $ipo['issuePrice'] ) ? ( '₹' . $ipo['issuePrice'] ) : '—',
		'open_date'    => '',
		'close_date'   => '',
		'listing_date' => $d,
		'gmp'          => null,
		'gmp_percent'  => null,
		'gmp_source'   => null,
		'gmp2'         => null,
		'gmp2_percent' => null,
		'gmp2_source'  => null,
	);
}

// Fold in awaiting-listing issues from exchange feed
foreach ( (array) ( class_exists( 'IPOB_Data' ) ? IPOB_Data::get_exchange_scrape_feed() : array() ) as $row ) {
	if ( 'closed' !== strtolower( $row['status'] ?? '' ) ) continue;
	if ( ! empty( $row['listing_date'] ) && strtotime( $row['listing_date'] ) <= $now ) continue;
	$key = class_exists( 'IPOB_Data' ) ? IPOB_Data::normalize_name( $row['name'] ) : strtolower( $row['name'] );
	if ( isset( $seen[ $key ] ) ) continue;
	$seen[ $key ] = true;
	$rows[] = array(
		'name'         => $row['name'],
		'board'        => $row['board'] ?? 'mainboard',
		'status'       => 'awaiting-listing',
		'price_band'   => $row['price_band'] ?: '—',
		'open_date'    => $row['open_date'],
		'close_date'   => $row['close_date'],
		'listing_date' => $row['listing_date'],
		'gmp'          => null,
		'gmp_percent'  => null,
		'gmp_source'   => null,
		'gmp2'         => null,
		'gmp2_percent' => null,
		'gmp2_source'  => null,
	);
}

// Order: Open, Upcoming, Awaiting Listing, Listed
$status_order = array( 'open' => 0, 'upcoming' => 1, 'awaiting-listing' => 2, 'listed' => 3 );
usort( $rows, function( $a, $b ) use ( $status_order ) {
	$sa = $status_order[ strtolower( $a['status'] ) ] ?? 4;
	$sb = $status_order[ strtolower( $b['status'] ) ] ?? 4;
	if ( $sa !== $sb ) return $sa <=> $sb;
	return strcmp( $a['name'], $b['name'] );
} );
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Live Grey Market Intelligence</span>
		<h1 class="hero-title">IPO GMP Today: Live Grey Market Premium &amp; Gains</h1>
		<p class="hero-sub">Daily updated GMP figures, estimated listing prices, and investor demand for all active and upcoming issues.</p>
	</header>

	<?php
	// A4: Track record banner hidden until computed from stored listing prices and verified database
	?>

	<div class="table-controls" style="margin-bottom:14px;">
		<input type="search" id="ipob-table-search" placeholder="Search by company name…" class="ipob-search-input" style="padding:10px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:360px; font-size:14px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company</th>
					<th>Segment</th>
					<th>Status</th>
					<th>Price Band</th>
					<th>GMP (₹) <span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px;">Unofficial</span></th>
					<th>Est. Listing Price</th>
					<th>Est. Gain %</th>
					<th>Close Date</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $rows ) ) : ?>
					<?php foreach ( $rows as $r ) : ?>
						<?php
						$st = strtolower( $r['status'] ?? '' );
						$is_listed = ( 'listed' === $st );

						// Status logic (A4 §3): closed > 14 days without listing date is "Status unconfirmed"
						$is_unconfirmed = ( in_array( $st, array( 'closed', 'awaiting-listing' ), true )
							&& empty( $r['listing_date'] )
							&& ! empty( $r['close_date'] )
							&& ( time() - strtotime( $r['close_date'] ) > 14 * DAY_IN_SECONDS ) );

						if ( $is_unconfirmed ) {
							$st_label = 'Status unconfirmed';
							$st_badge = 'badge-board';
						} elseif ( $is_listed ) {
							$st_label = 'Listed';
							$st_badge = 'badge-board';
						} elseif ( 'open' === $st ) {
							$st_label = 'Open';
							$st_badge = 'status-pill-open';
						} elseif ( 'upcoming' === $st ) {
							$st_label = 'Upcoming';
							$st_badge = 'badge-board';
						} else {
							$st_label = 'Awaiting Listing';
							$st_badge = 'badge-board';
						}

						// Listed rows (A4 §4): hide live GMP quote; show dash
						$gmp_val = $is_listed ? null : ( $r['gmp'] ?? null );
						$gmp_pct = $is_listed ? null : ( $r['gmp_percent'] ?? null );

						// Est. listing price (A4 §2): show ONLY when a valid positive GMP exists
						$est_price = '—';
						if ( ! $is_listed && is_numeric( $gmp_val ) && (float) $gmp_val > 0 && ! empty( $r['price_band'] ) ) {
							if ( preg_match_all( '/[\d,]+(?:\.\d+)?/', (string) $r['price_band'], $matches ) ) {
								$nums = array_map( function( $v ) { return (float) str_replace( ',', '', $v ); }, $matches[0] );
								$cap = end( $nums );
								if ( $cap > 0 ) {
									$est_price = '₹' . number_format( $cap + (float) $gmp_val );
								}
							}
						}

						// Close date column (A4 §4): must show issue close date, NEVER "Listed 28 Oct"
						if ( ! empty( $r['close_date'] ) ) {
							$close_date_col = function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $r['close_date'], 'j M Y' ) : date( 'j M Y', strtotime( $r['close_date'] ) );
						} elseif ( $is_listed ) {
							$close_date_col = '—';
						} else {
							$close_date_col = 'TBA';
						}

						// Formatting (A4 §5): segment label SME and Mainboard; normalised price band
						$segment_label = function_exists( 'ipob_format_segment' ) ? ipob_format_segment( $r['board'] ?? 'mainboard' ) : ucfirst( $r['board'] ?? 'mainboard' );
						$band_formatted = function_exists( 'ipob_format_price_band_display' ) ? ipob_format_price_band_display( $r['price_band'] ?? '' ) : ( $r['price_band'] ?: '—' );
						?>
						<tr>
							<td><strong><?php echo ipob_hub_link_html( $r['name'] ?? '', $r['slug'] ?? '' ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( $segment_label ); ?></span></td>
							<td><span class="<?php echo esc_attr( $st_badge ); ?>"><?php echo esc_html( $st_label ); ?></span></td>
							<td class="tnum"><?php echo esc_html( $band_formatted ); ?></td>
							<td class="tnum" style="<?php echo ( $gmp_val !== null && 0.0 !== (float) $gmp_val ) ? 'color:var(--color-gain); font-weight:700;' : ''; ?>">
								<?php
								if ( $is_listed ) {
									echo '—';
								} elseif ( function_exists( 'ipob_gmp_display' ) ) {
									echo esc_html( ipob_gmp_display( $gmp_val ) );
								} else {
									echo ( $gmp_val !== null && 0.0 !== (float) $gmp_val ) ? ( '₹' . esc_html( $gmp_val ) ) : 'No quote yet';
								}
								?>
							</td>
							<td class="tnum"><?php echo esc_html( $est_price ); ?></td>
							<td class="tnum" style="<?php echo ( $gmp_pct !== null && $gmp_pct >= 0 ) ? 'color:var(--color-gain); font-weight:700;' : ( $gmp_pct !== null ? 'color:var(--color-loss); font-weight:700;' : '' ); ?>">
								<?php echo ( ! $is_listed && $gmp_pct !== null ) ? ( ( $gmp_pct >= 0 ? '+' : '' ) . esc_html( $gmp_pct ) . '%' ) : '—'; ?>
							</td>
							<td class="tnum"><?php echo esc_html( $close_date_col ); ?></td>
						</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="8" style="text-align:center; padding:24px; color:var(--text-muted);">
							Live GMP trackers currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>

	<p style="font-size:12px; color:var(--text-muted); margin-top:14px; line-height:1.6;">
		* Grey Market Premium (GMP) is an unregulated, unofficial sentiment indicator quoting in informal off-market dealer networks. It carries no exchange guarantee. Always refer to official RHP filings and SEBI disclosures before making bidding decisions.
	</p>
	</main>
</div>

<?php get_footer(); ?>
