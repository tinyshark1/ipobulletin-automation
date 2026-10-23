<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

// Fetch latest posts for hero and feed
$latest_posts = get_posts( array(
	'numberposts' => 7,
	'post_status' => 'publish',
) );

$hero_post = ! empty( $latest_posts ) ? $latest_posts[0] : null;
$feed_posts = array_slice( $latest_posts, 1 );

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
							<?php
							// Hero badge: keep "Top Market Story" unless the hero post is an evergreen IPO Guide.
							// Real slug verified live: GET /wp-json/wp/v2/categories => {"id":26,"name":"IPO Guides","slug":"ipo-guides"}
							$hero_badge      = '⭐ Top Market Story';
							$hero_badge_slug = '';
							$hero_cats       = get_the_category( $hero_post->ID );
							if ( ! empty( $hero_cats ) ) {
								foreach ( $hero_cats as $hero_cat ) {
									if ( 'ipo-guides' === $hero_cat->slug ) {
										$hero_badge      = $hero_cat->name;
										$hero_badge_slug = $hero_cat->slug;
										break;
									}
								}
							}
							?>
							<?php if ( $hero_badge_slug ) : ?>
								<a class="badge-teal" href="<?php echo esc_url( get_category_link( get_category_by_slug( $hero_badge_slug )->term_id ) ); ?>"><?php echo esc_html( $hero_badge ); ?></a>
							<?php else : ?>
								<span class="badge-teal"><?php echo esc_html( $hero_badge ); ?></span>
							<?php endif; ?>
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
						<span class="trust-item">📊 Data: NSE/BSE</span>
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
					<span style="font-size:10px; color:var(--text-light);">Source: <?php echo esc_html( $market['source'] ?? 'Yahoo Finance via IPO Bulletin API' ); ?></span>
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
						<h3 class="ipo-name"><?php echo esc_html( $ipo['name'] ?? 'IPO Issue' ); ?></h3>
						<span class="badge-board <?php echo esc_attr( strtolower( $ipo['board'] ?? 'mainboard' ) ); ?>">
							<?php echo esc_html( $ipo['board'] ?? 'Mainboard' ); ?>
						</span>
					</div>
					<div class="ipo-card-metrics">
						<div>
							<div class="metric-box-label">Price Band</div>
							<div class="metric-box-val tnum"><?php echo esc_html( $ipo['price_band'] ?? 'TBA' ); ?></div>
						</div>
						<div>
							<div class="metric-box-label">Lot Size</div>
							<div class="metric-box-val tnum"><?php
								$lot_val = trim( (string) ( $ipo['lot_size'] ?? '' ) );
								echo ( empty( $lot_val ) || '—' === $lot_val || 'TBA' === $lot_val ) ? 'Lot size n/a' : ( esc_html( $lot_val ) . ' Shares' );
							?></div>
						</div>
					</div>
					<?php
					$sub_text = ( ! empty( $ipo['subscription'] ) && '—' !== $ipo['subscription'] ) ? $ipo['subscription'] : '—';
					$sub_pct = floatval( $ipo['subscription'] ?? 0 );
					$fill_width = ( $sub_pct > 0 ) ? min( 100, max( 5, round( $sub_pct * 25 ) ) ) : 0;
					$gmp_text = ( ! empty( $ipo['gmp'] ) && '—' !== $ipo['gmp'] ) ? $ipo['gmp'] : 'GMP n/a';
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

				<div class="gmp-badge-row">
					<span style="color:var(--text-muted); font-size:12px;">Grey Market Premium <span style="font-size:10px; font-weight:600; color:#d97706; background:rgba(245,158,11,0.12); padding:1px 4px; border-radius:3px;">Unofficial</span></span>
					<span class="gmp-val-highlight tnum"><?php echo esc_html( $gmp_text ); ?></span>
				</div>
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

		<div class="ipo-card-grid">
			<?php foreach ( $feed_posts as $post_item ) : ?>
			<article class="ipo-card">
				<?php
				$card_thumb = function_exists( 'ipob_get_safe_post_thumbnail_html' )
					? ipob_get_safe_post_thumbnail_html( $post_item->ID, 'medium_large', 'post-card-thumb' )
					: ( has_post_thumbnail( $post_item->ID ) ? get_the_post_thumbnail( $post_item->ID, 'medium_large', array( 'class' => 'post-card-thumb', 'loading' => 'lazy', 'alt' => esc_attr( get_the_title( $post_item->ID ) ) ) ) : '' );
				?>
				<?php if ( ! empty( $card_thumb ) ) : ?>
					<a href="<?php echo esc_url( get_permalink( $post_item->ID ) ); ?>" style="display:block; margin-bottom:12px; border-radius:8px; overflow:hidden;">
						<?php echo $card_thumb; ?>
					</a>
				<?php endif; ?>
				<div>
					<?php
					$primary_cat = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_item->ID ) : null;
					if ( $primary_cat ) :
					?>
						<a class="badge-teal" style="margin-bottom:8px;" href="<?php echo esc_url( get_category_link( $primary_cat->term_id ) ); ?>"><?php echo esc_html( $primary_cat->name ); ?></a>
					<?php endif; ?>
					<h3 class="ipo-name" style="margin:8px 0; font-size:16px;">
						<a href="<?php echo esc_url( get_permalink( $post_item->ID ) ); ?>">
							<?php echo esc_html( get_the_title( $post_item->ID ) ); ?>
						</a>
					</h3>
					<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
						<?php echo esc_html( wp_trim_words( get_the_excerpt( $post_item->ID ), 16 ) ); ?>
					</p>
				</div>
				<div style="margin-top:14px; pt:10px; border-top:1px solid var(--border-light); font-size:12px; color:var(--text-muted); display:flex; justify-content:space-between;">
					<span><?php echo esc_html( get_the_date( 'j M Y', $post_item->ID ) ); ?></span>
					<span>By Team IPO Bulletin</span>
				</div>
			</article>
			<?php endforeach; ?>
		</div>
	</section>
</main>

<?php get_footer(); ?>
