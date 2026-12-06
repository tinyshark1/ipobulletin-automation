<?php
/**
 * Template Name: Subscription Tracker
 *
 * Dedicated live demand tracking across QIB, NII, Retail quotas.
 * Sets canonical tag pointing to /open-ipos/ to consolidate authority.
 */
if ( ! defined( 'ABSPATH' ) ) exit;

// Consolidate canonical to /open-ipos without duplicating AIOSEO's canonical tag
add_filter( 'aioseo_canonical_url', function() {
	return untrailingslashit( home_url( '/open-ipos' ) );
}, 99 );
add_filter( 'get_canonical_url', function() {
	return untrailingslashit( home_url( '/open-ipos' ) );
}, 99 );
if ( ! defined( 'AIOSEO_VERSION' ) ) {
	add_action( 'wp_head', function() {
		echo '<link rel="canonical" href="' . esc_url( untrailingslashit( home_url( '/open-ipos' ) ) ) . '" />' . "\n";
	}, 1 );
}

get_header();

$open_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_open_ipos( 60 ) : array();
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Live Bidding Tracker</span>
		<h1 class="hero-title">IPO Subscription Status: Live Demand Today</h1>
		<p class="hero-sub">
			Real-time subscription figures, bidding multiples, and quota demand (Retail, NII, QIB) for actively open IPOs on NSE &amp; BSE.
		</p>
	</header>

	<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
		<input type="search" id="ipob-table-search" placeholder="Search open IPOs by company…" class="ipob-search-input" style="padding:8px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:320px; font-size:13px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Board</th>
					<th>Closes</th>
					<th>Price Band</th>
					<th>Overall Demand</th>
					<th>Live GMP (Unofficial)</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $open_ipos ) ) : ?>
					<?php foreach ( $open_ipos as $o ) : ?>
					<tr>
						<td><strong><?php echo esc_html( $o['name'] ?? '' ); ?></strong></td>
						<td><span class="badge-board"><?php echo esc_html( $o['board'] ?? 'Mainboard' ); ?></span></td>
						<td class="tnum"><?php echo esc_html( $o['close_date'] ?? 'TBA' ); ?></td>
						<td class="tnum"><?php echo esc_html( $o['price_band'] ?? 'TBA' ); ?></td>
						<td class="tnum" style="font-weight:700; color:var(--text-main);"><?php echo esc_html( $o['subscription'] ?? '—' ); ?></td>
						<td class="tnum" style="color:var(--color-gain); font-weight:700;">
							<?php echo esc_html( ( ! empty( $o['gmp'] ) && 'Estimating' !== $o['gmp'] ) ? $o['gmp'] : '—' ); ?>
							<?php if ( ! empty( $o['gmp'] ) && '—' !== $o['gmp'] && 'Estimating' !== $o['gmp'] ) : ?>
								<span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px; margin-left:3px;">Unofficial</span>
							<?php endif; ?>
						</td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
							No IPOs are currently open for public bidding today.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>

	<?php
	$content = get_post_field( 'post_content', get_the_ID() );
	if ( ! empty( $content ) ) : ?>
		<div class="entry-content ipob-sub-tracker-auto" style="margin-top:28px;">
			<?php echo apply_filters( 'the_content', $content ); ?>
		</div>
	<?php endif; ?>
	</main>
</div>

<?php get_footer(); ?>
