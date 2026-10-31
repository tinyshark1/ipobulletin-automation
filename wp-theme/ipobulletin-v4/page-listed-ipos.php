<?php
/**
 * Template Name: Listed IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$rows = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();
$rows = function_exists( 'ipob_fallback_closed_listed' ) ? ipob_fallback_closed_listed( $rows ) : $rows;
$listed_ipos = array();
$seen_listed = array();
foreach ( $rows as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
	$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
	if ( in_array( $st, array( 'Listed', 'Recently listed' ), true ) ) {
		$key = strtolower( trim( $r['slug'] ?? $r['name'] ) );
		if ( ! isset( $seen_listed[ $key ] ) ) {
			$seen_listed[ $key ] = true;
			$listed_ipos[] = $r;
		}
	}
}
usort( $listed_ipos, function ( $a, $b ) {
	return strcmp( (string) ( $b['listing_date'] ?? '' ), (string) ( $a['listing_date'] ?? '' ) );
} );
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Secondary Market Debuts</span>
		<h1 class="hero-title">Recently Listed IPOs: Listing Price &amp; Gains %</h1>
		<p class="hero-sub">Listing-day performance vs issue price across recent Mainboard and SME debuts on NSE and BSE.</p>
	</header>

	<div class="table-controls" style="margin-bottom:14px;">
		<input type="search" id="ipob-table-search" placeholder="Search listed companies…" class="ipob-search-input" style="padding:10px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:360px; font-size:14px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Listing Date</th>
					<th>Issue Price</th>
					<th>Listing day close</th>
					<th>Debut Gain %</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $listed_ipos ) ) : ?>
					<?php foreach ( $listed_ipos as $l ) : ?>
					<?php
					$issue_p = ( isset( $l['issue_price'] ) && is_numeric( $l['issue_price'] ) && (float) $l['issue_price'] > 0 )
						? (float) $l['issue_price'] : null;
					$close_p = ( isset( $l['listing_close'] ) && is_numeric( $l['listing_close'] ) && (float) $l['listing_close'] > 0 )
						? (float) $l['listing_close']
						: ( ( isset( $l['listing_price'] ) && is_numeric( $l['listing_price'] ) && (float) $l['listing_price'] > 0 ) ? (float) $l['listing_price'] : null );

					$gain_str = 'Listing data updating';
					$gain_cls = '';
					if ( $issue_p !== null && $close_p !== null && $issue_p > 0 ) {
						$calc_pct = ( ( $close_p - $issue_p ) / $issue_p ) * 100;
						$gain_str = sprintf( '%+.2f%%', $calc_pct );
						$gain_cls = $calc_pct >= 0 ? 'color:var(--color-gain);' : 'color:var(--color-loss);';
					} elseif ( isset( $l['listing_gain_pct'] ) && is_numeric( $l['listing_gain_pct'] ) ) {
						$calc_pct = (float) $l['listing_gain_pct'];
						$gain_str = sprintf( '%+.2f%%', $calc_pct );
						$gain_cls = $calc_pct >= 0 ? 'color:var(--color-gain);' : 'color:var(--color-loss);';
					}

					$date_str = ! empty( $l['listing_date'] )
						? ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $l['listing_date'], 'j M Y' ) : date( 'j M Y', strtotime( $l['listing_date'] ) ) )
						: 'Listing data updating';
					?>
					<tr>
						<td><strong><?php echo ipob_hub_link_html( $l['name'] ?? '', $l['slug'] ?? '' ); ?></strong></td>
						<td class="tnum"><?php echo esc_html( $date_str ); ?></td>
						<td class="tnum"><?php echo $issue_p !== null ? ( '₹' . esc_html( number_format( $issue_p, 2 ) ) ) : '<span style="color:var(--text-muted); font-size:12px;">Listing data updating</span>'; ?></td>
						<td class="tnum"><?php echo $close_p !== null ? ( '₹' . esc_html( number_format( $close_p, 2 ) ) ) : '<span style="color:var(--text-muted); font-size:12px;">Listing data updating</span>'; ?></td>
						<td class="tnum" style="<?php echo esc_attr( $gain_cls ); ?> font-weight:700;">
							<?php if ( '' !== $gain_cls ) : ?>
								<?php echo esc_html( $gain_str ); ?>
							<?php else : ?>
								<span style="color:var(--text-muted); font-size:12px; font-weight:normal;">Listing data updating</span>
							<?php endif; ?>
						</td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="5" style="text-align:center; padding:24px; color:var(--text-muted);">
							No recently listed IPOs right now.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>

	<p style="font-size:12px; color:var(--text-muted); margin-top:16px; line-height:1.5;">
		Source: Official NSE &amp; BSE trading debut records. Data as of <?php echo esc_html( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( 'now', 'j M Y, H:i' ) : date( 'j M Y, H:i' ) ); ?> IST.
	</p>
	</main>
</div>

<?php get_footer(); ?>
