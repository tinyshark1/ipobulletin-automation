<?php
/**
 * Template Name: Listing Performance
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$listed = class_exists( 'IPOB_Data' ) ? (array) IPOB_Data::get_calendar_data( 'listed' ) : array();

$rows = array();
foreach ( $listed as $ipo ) {
	$symbol = strtoupper( $ipo['symbol'] ?? '' );
	if ( ! $symbol ) continue;
	$issue_price = $ipo['issuePrice'] ?? null;
	$perf = function_exists( 'ipob_get_ipo_performance' ) ? ipob_get_ipo_performance( $symbol, $issue_price ) : null;
	if ( ! $perf || $perf['listing_gain'] === null ) continue;
	$rows[] = array(
		'name'         => $ipo['companyName'] ?? $symbol,
		'board'        => ucfirst( $ipo['board'] ?? ( ( $ipo['type'] ?? '' ) === 'SME' ? 'sme' : 'mainboard' ) ),
		'listing_date' => $ipo['listingDate'] ?? '',
		'issue_price'  => $issue_price,
		'issue_size'   => $ipo['issueSize'] ?? null,
		'ltp'          => $perf['ltp'],
		'gain'         => $perf['listing_gain'],
		'high52'       => $perf['week52_high'],
		'low52'        => $perf['week52_low'],
	);
}

// Sort best-performing first
usort( $rows, function( $a, $b ) { return $b['gain'] <=> $a['gain']; } );
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Secondary Market Debuts</span>
		<h1 class="hero-title">IPO Listing Performance &amp; Post-Listing Returns</h1>
		<p class="hero-sub">Tracking debut performance, current market price (LTP), and post-listing gains vs issue prices across recent debuts.</p>
	</header>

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
					<th>Listing Date</th>
					<th>Issue Price</th>
					<th>Current LTP</th>
					<th>Listing Gain %</th>
					<th>52-Week High</th>
					<th>52-Week Low</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $rows ) ) : ?>
					<?php foreach ( $rows as $r ) : ?>
						<?php
						$gain = (float) $r['gain'];
						$gain_class = $gain >= 0 ? 'color:var(--color-gain);' : 'color:var(--color-loss);';
						?>
						<tr>
							<td><strong><?php echo esc_html( $r['name'] ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( $r['board'] ); ?></span></td>
							<td class="tnum"><?php echo esc_html( $r['listing_date'] ? date( 'j M Y', strtotime( $r['listing_date'] ) ) : '—' ); ?></td>
							<td class="tnum"><?php echo $r['issue_price'] ? ( '₹' . number_format( (float)$r['issue_price'], 2 ) ) : '—'; ?></td>
							<td class="tnum"><?php echo $r['ltp'] ? ( '₹' . number_format( (float)$r['ltp'], 2 ) ) : '—'; ?></td>
							<td class="tnum" style="<?php echo esc_attr( $gain_class ); ?> font-weight:700;">
								<?php echo ( $gain >= 0 ? '+' : '' ) . number_format( $gain, 2 ) . '%'; ?>
							</td>
							<td class="tnum"><?php echo $r['high52'] ? ( '₹' . number_format( (float)$r['high52'], 2 ) ) : '—'; ?></td>
							<td class="tnum"><?php echo $r['low52'] ? ( '₹' . number_format( (float)$r['low52'], 2 ) ) : '—'; ?></td>
						</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="8" style="text-align:center; padding:24px; color:var(--text-muted);">
							Historical performance feed currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
</div>

<?php get_footer(); ?>
