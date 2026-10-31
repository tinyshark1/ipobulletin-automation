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

// Live open & upcoming IPOs query from unified single source (N28 §9)
$all_issues = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();
$open_ipos = array();
$upcoming_ipos = array();
$seen_open = array();
$seen_upcoming = array();

foreach ( $all_issues as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
	$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
	$key = strtolower( trim( $r['slug'] ?? $r['name'] ) );
	if ( 'Open' === $st ) {
		if ( ! isset( $seen_open[ $key ] ) ) {
			$seen_open[ $key ] = true;
			$r['home_status_label'] = 'Open';
			$r['home_status_slug']  = 'open';
			$open_ipos[] = $r;
		}
	} elseif ( 'Upcoming' === $st ) {
		if ( ! isset( $seen_upcoming[ $key ] ) ) {
			$seen_upcoming[ $key ] = true;
			$r['home_status_label'] = 'Opening soon';
			$r['home_status_slug']  = 'opening-soon';
			$upcoming_ipos[] = $r;
		}
	}
}

// Sort upcoming issues by soonest open_date ascending
usort( $upcoming_ipos, function( $a, $b ) {
	$da = ! empty( $a['open_date'] ) ? $a['open_date'] : '9999-99-99';
	$db = ! empty( $b['open_date'] ) ? $b['open_date'] : '9999-99-99';
	return strcmp( $da, $db );
} );

// Real pipeline count: total tracked open + upcoming issues
$pipeline_active_count = count( $open_ipos ) + count( $upcoming_ipos );

// Build display cards for "Current Open Public Issues"
// Minimum 4 cards: open cards first; if < 4, fill remaining slots with soonest upcoming under "Opening soon"
$display_cards = array();
foreach ( $open_ipos as $o ) {
	$display_cards[] = $o;
}
if ( count( $display_cards ) < 4 ) {
	$needed = 4 - count( $display_cards );
	foreach ( $upcoming_ipos as $u ) {
		if ( $needed <= 0 ) break;
		$display_cards[] = $u;
		$needed--;
	}
}

$has_more_than_8 = count( $display_cards ) > 8;
$home_open_cards = array_slice( $display_cards, 0, 8 );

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
					$hero_gmt_ts = get_post_time( 'U', true, $hero_post->ID );
					$hero_time = $hero_gmt_ts ? ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $hero_gmt_ts, 'H:i' ) : date( 'H:i', $hero_gmt_ts ) ) : get_the_time( 'H:i', $hero_post );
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
						<span class="status-pill-closed" style="font-size:12px; color:var(--text-muted); font-weight:600;">Market closed (<?php echo esc_html( $market['status_text'] ?? 'Last close' ); ?>)</span>
					<?php endif; ?>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">USD / INR</span>
					<span class="quick-stat-val tnum"><?php echo ( ! empty( $market['usdinr'] ) && '—' !== $market['usdinr'] && 'Data updating' !== $market['usdinr'] ) ? ( '₹' . esc_html( $market['usdinr'] ) ) : 'Data updating'; ?></span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Nifty 50</span>
					<span class="quick-stat-val tnum">
						<?php echo esc_html( ! empty( $market['nifty50'] ) && '—' !== $market['nifty50'] ? $market['nifty50'] : 'Data updating' ); ?>
						<?php if ( ! empty( $market['nifty_chg'] ) && '—' !== $market['nifty_chg'] ) : ?>
							<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
							<span style="color:var(<?php echo $is_down ? '--color-loss' : '--color-gain'; ?>); font-size:12px;"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
						<?php endif; ?>
					</span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Sensex</span>
					<span class="quick-stat-val tnum">
						<?php echo esc_html( ! empty( $market['sensex'] ) && '—' !== $market['sensex'] ? $market['sensex'] : 'Data updating' ); ?>
						<?php if ( ! empty( $market['sensex_chg'] ) && '—' !== $market['sensex_chg'] ) : ?>
							<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
							<span style="color:var(<?php echo $is_down ? '--color-loss' : '--color-gain'; ?>); font-size:12px;"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
						<?php endif; ?>
					</span>
				</div>
				<div class="quick-stat-row">
					<span class="quick-stat-label">Pipeline Active</span>
					<span class="quick-stat-val tnum"><?php echo esc_html( (int) $pipeline_active_count ); ?> Issues Tracked</span>
				</div>
				<div style="margin-top:14px; text-align:center;">
					<a href="<?php echo esc_url( home_url( '/ipo-calendar/' ) ); ?>" class="see-all-link" style="font-size:13px; font-weight:700;">
						View IPO calendar →
					</a>
				</div>
				<div style="font-size:11px; color:var(--text-muted); margin-top:8px; text-align:center; line-height:1.4;">
					<?php if ( ! empty( $market['status'] ) && 'Open' === $market['status'] ) : ?>
						Data as of <?php echo esc_html( ! empty( $market['timestamp'] ) && '—' !== $market['timestamp'] ? $market['timestamp'] : 'Data updating' ); ?><br>
					<?php else : ?>
						<?php echo esc_html( $market['status_text'] ?? ( 'Last close, ' . ( $market['close_date'] ?? '30 Oct' ) ) ); ?><br>
					<?php endif; ?>
					<span style="font-size:10px; color:var(--text-light);">Market data via IPO Bulletin</span>
				</div>
			</div>
		</div>
	</section>

	<!-- OPEN IPOS SECTION (N28 §9: Compact 4-col desktop, 2 tablet, 1 phone; min 4 cards, max 8 + view all) -->
	<section style="margin-top:20px;">
		<div class="section-title-row">
			<h2 class="section-title">🟢 Current Open Public Issues</h2>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="see-all-link">View All Open IPOs →</a>
		</div>

		<?php if ( ! empty( $home_open_cards ) ) : ?>
		<div class="home-open-card-grid">
			<?php foreach ( $home_open_cards as $ipo ) : ?>
			<?php
			$board_label = 'sme' === strtolower( (string) ( $ipo['board'] ?? '' ) ) ? 'SME' : 'Mainboard';
			$status_label = $ipo['home_status_label'] ?? 'Open';
			$status_slug  = $ipo['home_status_slug'] ?? 'open';
			$price_band   = ! empty( $ipo['price_band'] ) ? $ipo['price_band'] : 'TBA';
			$lot_text     = function_exists( 'ipob_lot_text' ) ? ipob_lot_text( $ipo['lot_size'] ?? '' ) : ( ! empty( $ipo['lot_size'] ) ? ( $ipo['lot_size'] . ' Shares' ) : '—' );
			$d_open       = function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['open_date'] ?? '' ) : '';
			$d_close      = function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['close_date'] ?? '' ) : '';
			if ( $d_open && $d_close ) {
				$dates_display = $d_open . ' – ' . $d_close;
			} elseif ( $d_open ) {
				$dates_display = 'Opens ' . $d_open;
			} elseif ( ! empty( $ipo['dates'] ) ) {
				$dates_display = $ipo['dates'];
			} else {
				$dates_display = 'To be announced';
			}
			$gmp_display = function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $ipo['gmp'] ?? null ) : ( ( ! empty( $ipo['gmp'] ) && '—' !== $ipo['gmp'] ) ? $ipo['gmp'] : 'No quote yet' );
			$hub_url = $ipo['hub_url'] ?? ( function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $ipo['name'] ?? '', $ipo['slug'] ?? '' ) : home_url( '/open-ipos/' ) );
			?>
			<div class="home-open-card">
				<div class="home-open-card-header">
					<h3 class="home-open-card-name"><?php echo function_exists( 'ipob_hub_link_html' ) ? ipob_hub_link_html( $ipo['name'] ?? '', $ipo['slug'] ?? '' ) : esc_html( $ipo['name'] ?? '' ); ?></h3>
					<div class="home-open-chips">
						<span class="badge-board <?php echo esc_attr( strtolower( $board_label ) ); ?>">
							<?php echo esc_html( $board_label ); ?>
						</span>
						<span class="ipob-status-pill ipob-status-<?php echo esc_attr( $status_slug ); ?>" data-status="<?php echo esc_attr( strtolower( $status_label ) ); ?>">
							<?php echo esc_html( $status_label ); ?>
						</span>
					</div>
				</div>
				<div class="home-open-card-metrics">
					<div class="home-open-metric">
						<span class="metric-label">Price Band</span>
						<span class="metric-val tnum"><?php echo esc_html( $price_band ); ?></span>
					</div>
					<div class="home-open-metric">
						<span class="metric-label">Lot Size</span>
						<span class="metric-val tnum"><?php echo esc_html( $lot_text ); ?></span>
					</div>
					<div class="home-open-metric">
						<span class="metric-label">Dates</span>
						<span class="metric-val tnum"><?php echo esc_html( $dates_display ); ?></span>
					</div>
					<div class="home-open-metric">
						<span class="metric-label"><?php echo esc_html( function_exists( 'ipob_gmp_provenance_label' ) ? ipob_gmp_provenance_label( $ipo['sources_n'] ?? 0, $ipo['gmp_updated'] ?? '' ) : 'Unofficial GMP' ); ?></span>
						<span class="metric-val tnum gmp-val-text"><?php echo esc_html( $gmp_display ); ?></span>
					</div>
				</div>
				<a class="home-open-card-link" href="<?php echo esc_url( $hub_url ); ?>">View issue details →</a>
			</div>
			<?php endforeach; ?>
		</div>
		<?php if ( $has_more_than_8 ) : ?>
		<div style="text-align:center; margin-top:16px;">
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="see-all-link" style="font-weight:700;">View all open IPOs →</a>
		</div>
		<?php endif; ?>
		<?php else : ?>
		<div class="empty-state-box">
			<div class="empty-state-icon">📋</div>
			<p>No IPOs have an active bidding window today (<?php echo esc_html( function_exists( 'date_i18n' ) ? date_i18n( 'j M Y' ) : gmdate( 'j M Y' ) ); ?>).</p>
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
				<div class="research-card-media">
					<?php echo function_exists( 'ipob_category_media_tile' ) ? ipob_category_media_tile( $post_id, $cat_name, $cat_slug ) : ( function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id ) : '' ); ?>
				</div>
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
