<?php
/**
 * Template Name: IPO GMP Tracker
 *
 * Dedicated live GMP tracker focusing on unofficial grey market premiums, Kostak, and subject to sauda rates.
 * Sets canonical tag pointing to /gmp-updates/ to consolidate authority.
 */
if ( ! defined( 'ABSPATH' ) ) exit;

// Consolidate canonical to /gmp-updates without duplicating AIOSEO's canonical tag
add_filter( 'aioseo_canonical_url', function() {
	return untrailingslashit( home_url( '/gmp-updates' ) );
}, 99 );
add_filter( 'get_canonical_url', function() {
	return untrailingslashit( home_url( '/gmp-updates' ) );
}, 99 );
if ( ! defined( 'AIOSEO_VERSION' ) ) {
	add_action( 'wp_head', function() {
		echo '<link rel="canonical" href="' . esc_url( untrailingslashit( home_url( '/gmp-updates' ) ) ) . '" />' . "\n";
	}, 1 );
}

get_header();

$current_year = gmdate( 'Y' );
$snapshot = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
$now = current_time( 'timestamp' );
$four_months_out = strtotime( '+4 months', $now );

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

// Fold in recent listings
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
	);
}
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Live Grey Market Intelligence</span>
		<h1 class="hero-title">Live IPO GMP Tracker <?php echo esc_html( $current_year ); ?>: Expected Premium &amp; Listing Gains</h1>
		<p class="hero-sub">
			Tracking unofficial Grey Market Premiums (GMP), expected debut prices, and estimated returns across upcoming, open, and recently listed Indian IPOs.
		</p>
	</header>

	<?php
	$tr = function_exists( 'ipob_data_get' ) ? ( ipob_data_get()['data']['track_record'] ?? array() ) : array();
	$tr_measured = isset( $tr['ipos_measured'] ) ? (int) $tr['ipos_measured'] : 0;
	$tr_within10 = isset( $tr['within_10_count'] ) ? (int) $tr['within_10_count'] : ( ( $tr_measured > 0 && isset( $tr['within_10_pct'] ) ) ? (int) round( $tr_measured * floatval( $tr['within_10_pct'] ) / 100 ) : 0 );
	if ( $tr_measured > 0 && $tr_within10 > 0 ) :
	?>
		<div class="gmp-track-record-banner" style="display:inline-flex; align-items:center; gap:8px; margin-bottom:16px; padding:8px 14px; background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.25); border-radius:6px; font-size:13px; color:var(--text-dark, #0f172a); font-weight:500;">
			<span>🎯</span>
			<span>Our GMP was within 10% of listing price for <strong><?php echo esc_html( $tr_within10 ); ?></strong> of <strong><?php echo esc_html( $tr_measured ); ?></strong> IPOs</span>
		</div>
	<?php endif; ?>

	<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
		<input type="search" id="ipob-table-search" placeholder="Search GMP tracker by company…" class="ipob-search-input" style="padding:8px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:320px; font-size:13px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Board</th>
					<th>Price Band</th>
					<th>Live GMP <span style="font-size:10px; color:#f59e0b; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px;">Unofficial</span></th>
					<th>Est. Listing Price</th>
					<th>Status</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $rows ) ) : ?>
					<?php foreach ( $rows as $r ) : ?>
					<?php
					$is_listed = ( 'listed' === ( $r['status'] ?? '' ) );
					$gmp_val = $r['gmp'] ?? null;
					$gmp_str = '—';
					$est_price = '—';
					if ( ! $is_listed && null !== $gmp_val ) {
						$gmp_str = '₹' . number_format( (float) $gmp_val, 0 );
						if ( ! empty( $r['gmp_percent'] ) ) {
							$gmp_str .= ' (' . ( (float) $r['gmp_percent'] >= 0 ? '+' : '' ) . number_format( (float) $r['gmp_percent'], 1 ) . '%)';
						}
						if ( ! empty( $r['price_band'] ) && preg_match( '/(\d+)(?:\s*-\s*(\d+))?/', $r['price_band'], $pm ) ) {
							$base_price = (float) ( $pm[2] ?? $pm[1] );
							if ( $base_price > 0 ) {
								$est_price = '₹' . number_format( $base_price + (float) $gmp_val, 0 );
							}
						}
					} elseif ( ! $is_listed ) {
						$gmp_str = 'No quote yet';
					}
					?>
					<tr>
						<td><strong><?php echo ipob_hub_link_html( $r['name'] ?? '', $r['slug'] ?? '' ); ?></strong></td>
						<td><span class="badge-board"><?php echo esc_html( ucfirst( $r['board'] ?? 'Mainboard' ) ); ?></span></td>
						<td class="tnum"><?php echo esc_html( $r['price_band'] ?: '—' ); ?></td>
						<td class="tnum" style="color:var(--color-gain); font-weight:700;">
							<?php echo esc_html( $gmp_str ); ?>
							<?php if ( ! $is_listed && '—' !== $gmp_str && 'Estimating' !== $gmp_str ) : ?>
								<span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px; margin-left:3px;">Unofficial</span>
							<?php endif; ?>
						</td>
						<td class="tnum"><?php echo esc_html( $est_price ); ?></td>
						<td>
							<?php if ( 'open' === ( $r['status'] ?? '' ) ) : ?>
								<span class="badge-status open">Open</span>
							<?php elseif ( 'listed' === ( $r['status'] ?? '' ) ) : ?>
								<span class="badge-status listed">Listed</span>
							<?php else : ?>
								<span class="badge-status upcoming">Upcoming</span>
							<?php endif; ?>
						</td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
							Live GMP tracker currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>

	<?php
	$content = get_post_field( 'post_content', get_the_ID() );
	if ( ! empty( $content ) ) : ?>
		<div class="entry-content ipob-gmp-tracker-auto" style="margin-top:28px;">
			<?php echo apply_filters( 'the_content', $content ); ?>
		</div>
	<?php endif; ?>
	</main>
</div>

<?php get_footer(); ?>
