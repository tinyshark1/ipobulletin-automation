<?php
/**
 * Template Name: IPO Calendar
 *
 * Dedicated timeline calendar view focusing on issue opening, closing, and listing dates.
 * Sets canonical tag pointing to /upcoming-ipos/ to consolidate authority.
 */
if ( ! defined( 'ABSPATH' ) ) exit;

// Add canonical link for SEO consolidation
add_action( 'wp_head', function() {
	echo '<link rel="canonical" href="' . esc_url( home_url( '/upcoming-ipos/' ) ) . '" />' . "\n";
}, 1 );

get_header();

$current_year = gmdate( 'Y' );
$upcoming_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_upcoming_ipos( 100 ) : array();
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Primary Market Schedule</span>
		<h1 class="hero-title">IPO Calendar <?php echo esc_html( $current_year ); ?>: Issue &amp; Listing Dates</h1>
		<p class="hero-sub">
			Comprehensive calendar schedule of upcoming and active IPOs in India. Key bidding dates, basis of allotment, and exchange listing timelines.
		</p>
	</header>

	<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
		<input type="search" id="ipob-table-search" placeholder="Search calendar by company…" class="ipob-search-input" style="padding:8px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:320px; font-size:13px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Board</th>
					<th>Issue Dates</th>
					<th>Price Band</th>
					<th>Issue Size (₹ Cr)</th>
					<th>GMP (Unofficial)</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $upcoming_ipos ) ) : ?>
					<?php foreach ( $upcoming_ipos as $u ) : ?>
					<tr>
						<td><strong><?php echo ipob_hub_link_html( $u['name'] ?? '', $u['slug'] ?? '' ); ?></strong></td>
						<td><span class="badge-board"><?php echo esc_html( $u['board'] ?? 'Mainboard' ); ?></span></td>
						<td class="tnum"><?php echo esc_html( $u['dates'] ?? 'TBA' ); ?></td>
						<td class="tnum"><?php echo esc_html( $u['price_band'] ?? 'TBA' ); ?></td>
						<td class="tnum"><?php echo esc_html( $u['size'] ?? 'TBA' ); ?></td>
						<td class="tnum" style="color:var(--color-gain); font-weight:700;">
							<?php echo esc_html( ( ! empty( $u['gmp'] ) && 'Estimating' !== $u['gmp'] ) ? $u['gmp'] : '—' ); ?>
							<?php if ( ! empty( $u['gmp'] ) && '—' !== $u['gmp'] && 'Estimating' !== $u['gmp'] ) : ?>
								<span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px; margin-left:3px;">Unofficial</span>
							<?php endif; ?>
						</td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
							Official primary issue calendar currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>

	<?php
	$content = get_post_field( 'post_content', get_the_ID() );
	if ( ! empty( $content ) ) : ?>
		<div class="entry-content ipob-upcoming-ipos-auto" style="margin-top:28px;">
			<?php echo apply_filters( 'the_content', $content ); ?>
		</div>
	<?php endif; ?>
	</main>
</div>

<?php get_footer(); ?>
