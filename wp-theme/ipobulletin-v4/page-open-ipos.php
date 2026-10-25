<?php
/**
 * Template Name: Open IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$all_issues = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();
$open_ipos = array();
$seen_open = array();
foreach ( $all_issues as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
	$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
	if ( 'Open' === $st ) {
		$key = strtolower( trim( $r['slug'] ?? $r['name'] ) );
		if ( ! isset( $seen_open[ $key ] ) ) {
			$seen_open[ $key ] = true;
			$open_ipos[] = $r;
		}
	}
}
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Live Bidding Tracker</span>
		<h1 class="hero-title">Open IPOs Today: Live Bidding &amp; Subscription</h1>
		<p class="post-meta-date"><?php echo (int) ipob_count( $open_ipos ); ?> issue<?php echo 1 === ipob_count( $open_ipos ) ? '' : 's'; ?> open for bidding today.</p>
		<p class="hero-sub">Track active bidding status across retail, NII, and QIB categories for all open issues.</p>
	</header>

	<div class="table-controls" style="margin-bottom:14px;">
		<input type="search" id="ipob-table-search" placeholder="Search open IPOs…" class="ipob-search-input" style="padding:10px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:360px; font-size:14px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company</th>
					<th>Board</th>
					<th>Price Band</th>
					<th>Lot Size</th>
					<th>Subscription</th>
					<th>Grey Market Premium <span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px;">Unofficial</span></th>
					<th>Closing Date</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $open_ipos ) ) : ?>
					<?php foreach ( $open_ipos as $ipo ) : ?>
						<?php
						$sub_text = ( ! empty( $ipo['subscription'] ) && '—' !== $ipo['subscription'] ) ? $ipo['subscription'] : '—';
						$gmp_text = function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $ipo['gmp'] ?? null ) : ( ( ! empty( $ipo['gmp'] ) && '—' !== $ipo['gmp'] ) ? $ipo['gmp'] : 'No quote yet' );
						?>
						<tr>
							<td><strong><?php echo ipob_hub_link_html( $ipo['name'] ?? '', $ipo['slug'] ?? '' ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( $ipo['board'] ?? 'Mainboard' ); ?></span></td>
							<td class="tnum"><?php echo esc_html( $ipo['price_band'] ?? 'TBA' ); ?></td>
							<td class="tnum"><?php echo esc_html( $ipo['lot_size'] ?? '—' ); ?></td>
							<td class="tnum" style="color:var(--brand-accent); font-weight:700;"><?php echo esc_html( $sub_text ); ?></td>
							<td class="tnum" style="color:var(--color-gain); font-weight:700;"><?php echo esc_html( $gmp_text ); ?></td>
							<td class="tnum"><?php echo esc_html( $ipo['close_date'] ?? 'TBA' ); ?></td>
						</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="7" style="text-align:center; padding:24px; color:var(--text-muted);">
							No IPOs have an active bidding window today (<?php echo esc_html( function_exists( 'date_i18n' ) ? date_i18n( 'j M Y' ) : gmdate( 'j M Y' ) ); ?>).
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
	<?php
	$content = function_exists( 'ipob_editor_intro' ) ? ipob_editor_intro( get_post_field( 'post_content', get_the_ID() ) ) : '';
	if ( ! empty( $content ) ) : ?>
		<div class="entry-content ipob-open-ipos-auto" style="margin-top:28px;">
			<?php echo apply_filters( 'the_content', $content ); ?>
		</div>
	<?php endif; ?>
	</main>
</div>

<?php get_footer(); ?>
