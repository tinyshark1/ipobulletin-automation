<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

// Fetch latest posts for hero and research feed (N27 §1: 8 cards in compact grid)
$latest_posts = get_posts( array(
	'numberposts' => 8,
	'post_status' => 'publish',
) );

$hero_post = ! empty( $latest_posts ) ? $latest_posts[0] : null;
$feed_posts = array_slice( $latest_posts, 0, 8 ); // N27: 8 research cards (legacy: array_slice( $latest_posts, 1 ))

// Live open IPOs query
$open_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_open_ipos() : array();
$upcoming_ipos = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_upcoming_ipos( 10 ) : array();

// Filter upcoming: strictly future issues that are not currently open
$open_names = array_map( function( $o ) { return strtolower( trim( $o['name'] ?? '' ) ); }, $open_ipos );
$upcoming_ipos = array_values( array_filter( $upcoming_ipos, function( $u ) use ( $open_names ) {
	$uname = strtolower( trim( $u['name'] ?? '' ) );
	return ! in_array( $uname, $open_names, true );
} ) );
$upcoming_ipos = array_slice( $upcoming_ipos, 0, 6 );

$market = function_exists( 'ipob_get_live_market_status' ) ? ipob_get_live_market_status() : array();
?>

<main class="container">
	<h1 class="site-main-heading">IPO GMP Today, Upcoming IPOs &amp; Allotment</h1>
	<!-- HERO SECTION (PHONE FIRST 390PX) -->
	<section class="hero-section">
		<div class="hero-grid">
			<?php if ( $hero_post ) : ?>
			<div class="hero-card">
				<div>
					<div class="hero-pill-row">
						<?php // 4.0.6: one badge helper, and the link goes to the category archive. ?>
						<?php echo ipob_hero_badge( $hero_post->ID ); ?>
						<span style="font-size:12px; color:var(--text-muted); font-weight:600;">
							<?php echo esc_html( get_the_date( 'j M Y', $hero_post->ID ) ); ?>
						</span>
					</div>
					<h2 class="hero-title">
						<a href="<?php echo esc_url( get_permalink( $hero_post->ID ) ); ?>">
							<?php echo esc_html( get_the_title( $hero_post->ID ) ); ?>
						</a>
					</h2>
					<p class="hero-sub">
						<?php echo esc_html( wp_trim_words( get_the_excerpt( $hero_post->ID ), 24 ) ); ?>
					</p>
				</div>

				<div class="hero-trust-row">
					<span class="trust-item">✍️ By <a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>" style="font-weight:600; text-decoration:underline;">Team IPO Bulletin</a></span>
					<?php if ( get_post_meta( $hero_post->ID, '_ipob_data_as_of', true ) ) : ?>
						<span class="trust-item">📊 Market data via IPO Bulletin</span>
					<?php endif; ?>
					<?php
					$hero_time = get_the_time( 'H:i', $hero_post );
					if ( empty( $hero_time ) && ! empty( $hero_post->post_date ) ) {
						$hero_ts = strtotime( str_replace( 'T', ' ', $hero_post->post_date ) );
						if ( $hero_ts ) {
							$hero_time = date( 'H:i', $hero_ts );
						}
					}
					?>
					<?php if ( ! empty( $hero_time ) ) : ?>
						<span class="trust-item">⏱️ <?php echo esc_html( $hero_time ); ?> IST</span>
					<?php endif; ?>
				</div>
			</div>
			<?php endif; ?>

			<!-- MARKET STATUS CARD -->
			<div class="market-quick-card">
				<div class="market-status-bar">
					<span style="font-weight:700; color:var(--text-main);">Live Primary Pulse</span>
					<?php if ( ! empty( $market['status'] ) && 'Open' === $market['status'] ) : ?>
						<span class="status-pill-open"><span class="pulse-dot"></span> Trading Active</span>
					<?php else : ?>
						<span class="status-pill-closed" style="font-size:12px; color:var(--text-muted); font-weight:600;">Market closed</span>
					<?php endif; ?>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">USD / INR</span>
					<span class="quick-stat-val tnum"><?php echo ( ! empty( $market['usdinr'] ) && '—' !== $market['usdinr'] ) ? ( '₹' . esc_html( $market['usdinr'] ) ) : '—'; ?></span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Nifty 50</span>
					<span class="quick-stat-val tnum">
						<?php echo esc_html( $market['nifty50'] ?? '—' ); ?>
						<?php if ( ! empty( $market['nifty_chg'] ) && '—' !== $market['nifty_chg'] ) : ?>
							<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
							<span style="color:var(<?php echo $is_down ? '--color-loss' : '--color-gain'; ?>); font-size:12px;"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
						<?php endif; ?>
					</span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Sensex</span>
					<span class="quick-stat-val tnum">
						<?php echo esc_html( $market['sensex'] ?? '—' ); ?>
						<?php if ( ! empty( $market['sensex_chg'] ) && '—' !== $market['sensex_chg'] ) : ?>
							<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
							<span style="color:var(<?php echo $is_down ? '--color-loss' : '--color-gain'; ?>); font-size:12px;"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
						<?php endif; ?>
					</span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Pipeline Active</span>
					<span class="quick-stat-val tnum"><?php echo esc_html( count( $upcoming_ipos ) + count( $open_ipos ) ); ?> Issues Tracked</span>
				</div>
				<div style="margin-top:14px; text-align:center;">
					<a href="<?php echo esc_url( home_url( '/ipo-calendar/' ) ); ?>" class="see-all-link" style="font-size:13px; font-weight:700;">
						View IPO calendar →
					</a>
				</div>
				<div style="font-size:11px; color:var(--text-muted); margin-top:8px; text-align:center; line-height:1.4;">
					Data as of <?php echo esc_html( $market['timestamp'] ?? '—' ); ?><br>
					<span style="font-size:10px; color:var(--text-light);">Market data via IPO Bulletin</span>
				</div>
			</div>
		</div>
	</section>

	<!-- OPEN IPOS SECTION -->
	<section style="margin-top:20px;">
		<div class="section-title-row">
			<h2 class="section-title">🟢 Current Open Public Issues</h2>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="see-all-link">View All Open IPOs →</a>
		</div>

		<?php if ( ! empty( $open_ipos ) ) : ?>
		<div class="ipo-card-grid">
			<?php foreach ( array_slice( $open_ipos, 0, 3 ) as $ipo ) : ?>
			<div class="ipo-card">
				<div>
					<div class="ipo-card-header">
						<h3 class="ipo-name"><?php echo ipob_hub_link_html( $ipo['name'] ?? '', $ipo['slug'] ?? '' ); ?></h3>
						<span class="badge-board <?php echo esc_attr( strtolower( $ipo['board'] ?? 'mainboard' ) ); ?>">
							<?php echo esc_html( $ipo['board'] ?? 'Mainboard' ); ?>
						</span>
						<?php if ( ! empty( $ipo['status_label'] ) ) : ?>
							<span class="ipob-status-pill" data-status="<?php echo esc_attr( strtolower( $ipo['status_label'] ) ); ?>"><?php echo esc_html( $ipo['status_label'] ); ?></span>
						<?php endif; ?>
					</div>
					<div class="ipo-card-metrics">
						<div>
							<div class="metric-box-label">Price Band</div>
							<div class="metric-box-val tnum"><?php echo esc_html( $ipo['price_band'] ?? 'TBA' ); ?></div>
						</div>
						<div>
							<div class="metric-box-label">Lot Size</div>
							<div class="metric-box-val tnum"><?php
								echo esc_html( ipob_lot_text( $ipo['lot_size'] ?? '' ) );
							?></div>
						</div>
						<div>
							<div class="metric-box-label">Opens</div>
							<div class="metric-box-val tnum"><?php echo esc_html( ipob_short_date( $ipo['open_date'] ?? '' ) ?: 'To be announced' ); ?></div>
						</div>
						<div>
							<div class="metric-box-label">Closes</div>
							<div class="metric-box-val tnum"><?php echo esc_html( ipob_short_date( $ipo['close_date'] ?? '' ) ?: 'To be announced' ); ?></div>
						</div>
						<?php if ( ! empty( $ipo['issue_size'] ) ) : ?>
						<div>
							<div class="metric-box-label">Issue Size</div>
							<div class="metric-box-val tnum"><?php echo esc_html( $ipo['issue_size'] ); ?></div>
						</div>
						<?php endif; ?>
					</div>
					<?php
					$sub_text = ( ! empty( $ipo['subscription'] ) && '—' !== $ipo['subscription'] ) ? $ipo['subscription'] : '—';
					$sub_pct = floatval( $ipo['subscription'] ?? 0 );
					$fill_width = ( $sub_pct > 0 ) ? min( 100, max( 5, round( $sub_pct * 25 ) ) ) : 0;
					$gmp_text = ipob_gmp_text( $ipo['gmp'] ?? '' );
					$gmp_seen = ipob_gmp_updated_label( $ipo['gmp_updated'] ?? '' );
					?>
					<div class="sub-progress-wrap">
						<div class="sub-progress-label">
							<span>Subscription</span>
							<span class="tnum" style="color:var(--brand-accent);"><?php echo esc_html( $sub_text ); ?></span>
						</div>
						<div class="sub-progress-bar">
							<div class="sub-progress-fill" style="width: <?php echo esc_attr( $fill_width ); ?>%;"></div>
						</div>
					</div>
				</div>

				<?php if ( ! empty( $ipo['listing_date'] ) ) : ?>
				<div class="ipo-card-dates">Lists <?php echo esc_html( ipob_short_date( $ipo['listing_date'] ) ); ?></div>
				<?php endif; ?>
				<div class="gmp-badge-row">
					<span class="gmp-label"><?php echo esc_html( function_exists( 'ipob_gmp_provenance_label' ) ? ipob_gmp_provenance_label( $ipo['sources_n'] ?? 0, $ipo['gmp_updated'] ?? '' ) : 'Unofficial GMP' ); ?></span>
					<span class="gmp-val-highlight tnum"><?php echo esc_html( function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $ipo['gmp'] ?? null ) : $gmp_text ); ?></span>
				</div>
				<a class="ipo-card-more" href="<?php echo esc_url( $ipo['hub_url'] ?? home_url( '/open-ipos/' ) ); ?>">Dates, allotment and every update →</a>
			</div>
			<?php endforeach; ?>
		</div>
		<?php else : ?>
		<div class="empty-state-box">
			<div class="empty-state-icon">📋</div>
			<p>No Mainboard or SME public issues are actively open for bidding today.</p>
			<p style="font-size:13px; margin-top:4px;"><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" style="color:var(--brand-accent); text-decoration:underline;">Check upcoming issues opening next week →</a></p>
		</div>
		<?php endif; ?>
	</section>

	<!-- UPCOMING IPOS TABLE PREVIEW -->
	<section style="margin-top:36px;">
		<div class="section-title-row">
			<h2 class="section-title">📅 Upcoming IPOs Pipeline (<?php echo gmdate( 'Y' ); ?>)</h2>
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="see-all-link">Full Table &amp; Filters →</a>
		</div>

		<div class="ipob-table-wrapper">
			<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
			<table class="ipob-table">
				<thead>
					<tr>
						<th>Company / Issue</th>
						<th>Board</th>
						<th>Issue Dates</th>
						<th>Price Band</th>
						<th>Issue Size</th>
						<th>Expected GMP <span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px;">Unofficial</span></th>
					</tr>
				</thead>
				<tbody>
					<?php if ( ! empty( $upcoming_ipos ) ) : ?>
						<?php foreach ( $upcoming_ipos as $u ) : ?>
						<tr>
							<td><strong><?php echo esc_html( $u['name'] ?? '' ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( $u['board'] ?? 'Mainboard' ); ?></span></td>
							<td class="tnum"><?php echo esc_html( $u['dates'] ?? 'TBA' ); ?></td>
							<td class="tnum"><?php echo esc_html( $u['price_band'] ?? 'TBA' ); ?></td>
							<td class="tnum"><?php echo esc_html( function_exists( 'ipob_format_crore' ) ? ipob_format_crore( $u['size'] ?? '' ) : ( $u['size'] ?? '—' ) ); ?></td>
							<td class="tnum" style="color:var(--color-gain); font-weight:700;"><?php echo esc_html( ( ! empty( $u['gmp'] ) && 'Estimating' !== $u['gmp'] ) ? $u['gmp'] : '—' ); ?></td>
						</tr>
						<?php endforeach; ?>
					<?php else : ?>
						<tr>
							<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
								Regulatory filings calendar updating. Check SEBI DRHP feed below.
							</td>
						</tr>
					<?php endif; ?>
				</tbody>
			</table>
		</div>
	</section>

	<!-- RECENT ANALYSIS FEED -->
	<section style="margin-top:36px;">
		<div class="section-title-row">
			<h2 class="section-title">📰 Latest Market &amp; IPO Research</h2>
			<a href="<?php echo esc_url( home_url( '/category/market-analysis/' ) ); ?>" class="see-all-link">View Archive →</a>
		</div>

		<div class="research-card-grid ipo-card-grid">
			<?php foreach ( $feed_posts as $feed_index => $post_item ) : ?>
			<?php
				$post_id   = $post_item->ID;
				$permalink = get_permalink( $post_id );
				$title     = get_the_title( $post_id );
				$date      = get_the_date( 'j M Y', $post_id );
				$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
				$cat_name  = $cat ? $cat->name : 'IPO Research';
				$cat_link  = $cat ? get_category_link( $cat->term_id ) : home_url( '/category/market-analysis/' );
				$cat_slug  = $cat ? strtolower( $cat->slug ) : 'market-analysis';
			?>
			<article class="research-card ipo-card">
				<a href="<?php echo esc_url( $permalink ); ?>" class="research-card-media" tabindex="-1" aria-hidden="true">
					<?php echo function_exists( 'ipob_category_media_tile' ) ? ipob_category_media_tile( $post_id, $cat_name, $cat_slug ) : ( function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id ) : '' ); ?>
				</a>
				<div class="research-card-body">
					<div class="research-card-meta">
						<?php echo ipob_primary_category_badge( $post_item->ID ); ?>
						<span class="research-card-date"><?php echo esc_html( $date ); ?></span>
					</div>
					<h3 class="research-card-title ipo-name">
						<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
					</h3>
				</div>
			</article>
			<?php endforeach; ?>
		</div>
	</section>
</main>

<?php get_footer(); ?>
