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
					<tr>
						<td><strong><?php echo ipob_hub_link_html( $l['name'] ?? '', $l['slug'] ?? '' ); ?></strong></td>
						<td class="tnum"><?php echo esc_html( ! empty( $l['listing_date'] ) ? date( 'j M Y', strtotime( $l['listing_date'] ) ) : '—' ); ?></td>
						<td class="tnum"><?php echo ! empty( $l['issue_price'] ) ? ( '₹' . esc_html( $l['issue_price'] ) ) : '—'; ?></td>
						<td class="tnum"><?php echo ! empty( $l['listing_price'] ) ? ( '₹' . esc_html( $l['listing_price'] ) ) : '—'; ?></td>
						<td class="tnum" style="<?php echo ( ! empty( $l['gain_pct'] ) && '—' !== $l['gain_pct'] ) ? ( strpos( (string)$l['gain_pct'], '-' ) === 0 ? 'color:var(--color-loss);' : 'color:var(--color-gain);' ) : ''; ?> font-weight:700;"><?php echo esc_html( $l['gain_pct'] ?? '—' ); ?></td>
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
	</main>
</div>

<?php get_footer(); ?>
