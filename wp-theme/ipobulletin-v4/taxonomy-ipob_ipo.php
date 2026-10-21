<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$term = get_queried_object();
$term_name = $term ? $term->name : 'Company IPO Hub';
$term_desc = $term ? $term->description : '';

// Check if entity is already listed on secondary markets (NSE/BSE)
$is_listed = false;
if ( class_exists( 'IPOB_Data' ) && method_exists( 'IPOB_Data', 'is_already_listed' ) ) {
	$is_listed = IPOB_Data::is_already_listed( $term_name );
}

// Check term meta for status if available
$hub_status   = $term ? get_term_meta( $term->term_id, 'status', true ) : '';
$hub_board    = $term ? get_term_meta( $term->term_id, 'board', true ) : '';
$open_date    = $term ? get_term_meta( $term->term_id, 'open_date', true ) : '';
$close_date   = $term ? get_term_meta( $term->term_id, 'close_date', true ) : '';
$listing_date = $term ? get_term_meta( $term->term_id, 'listing_date', true ) : '';
$issue_price  = $term ? get_term_meta( $term->term_id, 'issue_price', true ) : '';
$listing_price= $term ? get_term_meta( $term->term_id, 'listing_price', true ) : '';
$price_band   = $term ? get_term_meta( $term->term_id, 'price_band', true ) : '';
$subscription = $term ? get_term_meta( $term->term_id, 'subscription', true ) : '';
$gmp          = $term ? get_term_meta( $term->term_id, 'gmp', true ) : '';

$is_open = ( 'open' === $hub_status || 'bidding' === $hub_status );
$is_upcoming = ( 'upcoming' === $hub_status || 'drhp' === $hub_status || 'approved' === $hub_status );
if ( 'listed' === $hub_status ) {
	$is_listed = true;
}
?>

<div class="container" style="padding-top:24px; padding-bottom:24px;">
	<div style="padding-bottom:16px;">
		<span class="badge-teal" style="margin-bottom:8px;">
			<?php
			if ( $is_listed ) {
				echo '🏢 IPO hub (Listed)';
			} elseif ( $is_open ) {
				echo '🟢 Live IPO Bidding Hub (Open)';
			} else {
				echo '🏢 IPO hub';
			}
			?>
		</span>
		<h1 class="hero-title" style="margin-bottom:8px;"><?php echo esc_html( $term_name ); ?></h1>
		<?php if ( $term_desc ) : ?>
			<p class="hero-sub"><?php echo esc_html( $term_desc ); ?></p>
		<?php endif; ?>
	</div>

	<!-- HUB DETAILS & MARKET CARD -->
	<div class="hero-card" style="margin-bottom:28px;">
		<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:16px;">
			<div>
				<div class="metric-box-label">Board / Exchange</div>
				<div class="metric-box-val"><?php echo ( 'sme' === strtolower( (string) $hub_board ) ) ? 'NSE Emerge / BSE SME' : 'NSE / BSE Mainboard'; ?></div>
			</div>
			<?php if ( $is_listed ) : ?>
			<div>
				<div class="metric-box-label">Listing Date</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $listing_date ) ? esc_html( wp_date( 'j M Y', strtotime( $listing_date ) ) ) : '—'; ?></div>
			</div>
			<div>
				<div class="metric-box-label">Issue Price</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $issue_price ) ? ( '₹' . esc_html( $issue_price ) ) : '—'; ?></div>
			</div>
			<div>
				<div class="metric-box-label">Listing Price</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $listing_price ) ? ( '₹' . esc_html( $listing_price ) ) : '—'; ?></div>
			</div>
			<?php elseif ( $is_open ) : ?>
			<div>
				<div class="metric-box-label">Bidding Status</div>
				<div class="metric-box-val" style="color:var(--color-gain); font-weight:700;">🟢 Open for Subscription</div>
			</div>
			<div>
				<div class="metric-box-label">Price Band</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $price_band ) ? esc_html( $price_band ) : '—'; ?></div>
			</div>
			<div>
				<div class="metric-box-label">Live Subscription</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $subscription ) ? esc_html( $subscription ) : '—'; ?></div>
			</div>
			<div>
				<div class="metric-box-label">GMP (Unofficial)</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $gmp ) ? esc_html( $gmp ) : '—'; ?></div>
			</div>
			<?php else : ?>
			<div>
				<div class="metric-box-label">Security Type</div>
				<div class="metric-box-val">Equity Shares (Primary Issue)</div>
			</div>
			<div>
				<div class="metric-box-label">Regulatory Status</div>
				<div class="metric-box-val" style="color:var(--brand-accent);">SEBI DRHP / RHP Verification</div>
			</div>
			<div>
				<div class="metric-box-label">Expected Window</div>
				<div class="metric-box-val tnum"><?php echo ! empty( $open_date ) ? esc_html( wp_date( 'M Y', strtotime( $open_date ) ) ) : '—'; ?></div>
			</div>
			<?php endif; ?>
		</div>
	</div>

	<!-- "FOLLOW THIS IPO" BOX -->
	<div class="hero-card" style="margin-bottom:28px; border-left:4px solid var(--brand-accent); background:var(--bg-surface);">
		<h3 style="font-size:16px; font-weight:700; margin-bottom:6px;">🔔 Follow <?php echo esc_html( $term_name ); ?> Updates</h3>
		<p style="font-size:13px; color:var(--text-muted); margin-bottom:12px;">Get instant email alerts on new regulatory filings, earnings reports, and exchange disclosures. No account required.</p>
		<form class="signup-form-inline" method="post" action="" onsubmit="return false;" style="display:flex; gap:8px;">
			<input type="email" class="signup-input" placeholder="Enter your email address" style="max-width:320px;" required>
			<button class="btn-signup" type="submit">Follow IPO</button>
		</form>
	</div>

	<!-- ARTICLES LINKED TO THIS HUB -->
	<div class="section-title-row">
		<h2 class="section-title">📰 Complete Coverage & Chronological Updates</h2>
	</div>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<?php
			$card_thumb = function_exists( 'ipob_get_safe_post_thumbnail_html' )
				? ipob_get_safe_post_thumbnail_html( get_the_ID(), 'medium_large', 'post-card-thumb' )
				: ( has_post_thumbnail() ? get_the_post_thumbnail( get_the_ID(), 'medium_large', array( 'class' => 'post-card-thumb', 'loading' => 'lazy', 'alt' => esc_attr( get_the_title() ) ) ) : '' );
			if ( ! empty( $card_thumb ) ) : ?>
				<a href="<?php the_permalink(); ?>" style="display:block; margin-bottom:12px; border-radius:8px; overflow:hidden;">
					<?php echo $card_thumb; ?>
				</a>
			<?php endif; ?>
			<div>
				<div class="hero-pill-row">
					<span class="badge-teal"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				</div>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 20 ) ); ?>
				</p>
			</div>
			<div style="margin-top:14px; padding-top:10px; border-top:1px solid var(--border-light); font-size:12px; color:var(--text-muted);">
				Read Full Analysis →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<?php the_posts_pagination(); ?>
	<?php else : ?>
	<div class="empty-state-box">
		<p>No published articles currently linked to this entity hub. Updates will post as regulatory filings arrive.</p>
	</div>
	<?php endif; ?>
	
	<!-- HUB READER DISCUSSIONS -->
	<?php comments_template(); ?>
</div>

<?php get_footer(); ?>
