<?php
/**
 * IPO Bulletin — homepage IPO core.
 *
 * This is the heart of the homepage: three blocks in order —
 *   1. Upcoming IPOs (next 5-10, from the calendar feed)
 *   2. Open IPOs with live GMP (hover/tap reveals the data source)
 *   3. Recently listed IPOs as CoinMarketCap-style cards with a
 *      customisable 1D / 10D / 30D / 1Y performance toggle, LTP vs
 *      issue price, and 52-week high/low.
 *
 * Every card also gets a hidden JSON-LD FinancialProduct-ish snippet
 * (kept simple/valid as a Dataset+FAQ combo) so search engines and AI
 * answer engines (ChatGPT, Gemini, Perplexity, Claude) have a clean,
 * factual, citable summary to lift when someone asks about this IPO.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/**
 * ---------- Homepage ticker feed ----------
 * Builds the scrolling top ticker from real IPO data — open IPOs with
 * their GMP, and recently listed IPOs with their listing-day gain —
 * instead of blog posts, so the ticker stays meaningful even before any
 * posts have been published.
 */
function ipob_get_ticker_feed_items() {
	$gmp_items = array();

	$snapshot = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	$seen = array();
	foreach ( (array) $snapshot as $row ) {
		if ( strtolower( $row['status'] ) !== 'open' ) continue;
		if ( $row['gmp'] === null ) continue;
		$key = class_exists( 'IPOB_Data' ) ? IPOB_Data::normalize_name( $row['name'] ) : strtolower( $row['name'] );
		if ( isset( $seen[ $key ] ) ) continue; // guard against the same IPO appearing twice across blended sources
		$seen[ $key ] = true;
		$gmp_items[] = array(
			'label'       => $row['name'],
			'board'       => ! empty( $row['board'] ) ? $row['board'] : '',
			'value'       => '₹' . $row['gmp'] . ( $row['gmp_percent'] !== null ? ' (' . $row['gmp_percent'] . '%)' : '' ),
			'trend'       => ( $row['gmp_percent'] !== null && $row['gmp_percent'] < 0 ) ? 'down' : 'up',
			'sort_metric' => $row['gmp_percent'] !== null ? (float) $row['gmp_percent'] : 0,
		);
	}
	// Hottest GMP first — matches the "🔥 Latest GMP" framing better than API order.
	usort( $gmp_items, function( $a, $b ) { return $b['sort_metric'] <=> $a['sort_metric']; } );
	$gmp_items = array_slice( $gmp_items, 0, 12 );

	$listed_items = array();
	$listed = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_calendar_data( 'listed' ) : array();
	$cutoff = strtotime( '-30 days' );
	foreach ( array_slice( (array) $listed, 0, 10 ) as $ipo ) {
		$d = $ipo['listingDate'] ?? '';
		if ( ! $d || strtotime( $d ) < $cutoff ) continue;
		$symbol = strtoupper( $ipo['symbol'] ?? '' );
		if ( ! $symbol ) continue;
		$perf = ipob_get_ipo_performance( $symbol, $ipo['issuePrice'] ?? null );
		if ( ! $perf || $perf['listing_gain'] === null ) continue;
		$listed_items[] = array(
			'label' => $ipo['companyName'] ?? ( $ipo['name'] ?? $symbol ),
			'board' => '',
			'value' => ( $perf['listing_gain'] >= 0 ? '+' : '' ) . number_format( $perf['listing_gain'], 2 ) . '% since listing',
			'trend' => $perf['listing_gain'] < 0 ? 'down' : 'up',
		);
	}

	// GMP items lead (that's the ticker's headline purpose), listed performance follows.
	return array_merge( $gmp_items, $listed_items );
}

/**
 * ---------- Upcoming IPOs: Mainboard + SME, side by side ----------
 * Mirrors the "Upcoming IPO calendar" layout from ipowatch.in — two panels,
 * Mainboard and SME, each showing Company / Date range / Issue size, with
 * its own "View all" link through to a full dedicated list page. Board is
 * read from ipoalerts.in's own `type` field via IPOB_Data::get_merged_snapshot().
 */
function ipob_render_upcoming_ipos_content() {
	$rows = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	$upcoming = array_filter( (array) $rows, function( $r ) { return strtolower( $r['status'] ) === 'upcoming'; } );

	// Nothing upcoming at all — same fallback pattern as the Open tab: show
	// Recently Listed rather than an empty panel, with a clear note why.
	if ( empty( $upcoming ) ) {
		?>
		<p class="pulse-note" style="margin-bottom:14px;"><?php esc_html_e( 'No upcoming IPOs announced right now — showing recently listed IPOs instead.', 'ipo-bulletin' ); ?></p>
		<?php
		ipob_render_listed_ipos_content();
		return;
	}

	$mainboard = array_slice( array_values( array_filter( $upcoming, function( $r ) { return $r['board'] === 'mainboard'; } ) ), 0, 5 );
	$sme       = array_slice( array_values( array_filter( $upcoming, function( $r ) { return $r['board'] === 'sme'; } ) ), 0, 5 );
	?>
		<div class="upcoming-board-grid">
			<?php
			$panels = array(
				'mainboard' => array( 'label' => __( 'Mainboard IPOs', 'ipo-bulletin' ), 'rows' => $mainboard, 'link' => home_url( '/upcoming-ipos/?board=mainboard' ) ),
				'sme'       => array( 'label' => __( 'SME IPOs', 'ipo-bulletin' ),       'rows' => $sme,       'link' => home_url( '/upcoming-ipos/?board=sme' ) ),
			);
			foreach ( $panels as $key => $panel ) : ?>
				<div class="upcoming-panel">
					<div class="upcoming-panel-head">
						<span class="upcoming-panel-eyebrow"><?php esc_html_e( 'Upcoming IPO calendar', 'ipo-bulletin' ); ?> · 2026</span>
						<h3><?php echo esc_html( $panel['label'] ); ?></h3>
					</div>
					<?php if ( empty( $panel['rows'] ) ) : ?>
						<p class="sa-no-record"><?php esc_html_e( 'No upcoming IPOs are available in this segment right now. Dates and sizes will appear when announced.', 'ipo-bulletin' ); ?></p>
					<?php else : ?>
						<div class="upcoming-table-scroll">
						<table class="sa-table upcoming-table">
							<thead>
								<tr>
									<th><?php esc_html_e( 'Company', 'ipo-bulletin' ); ?></th>
									<th><?php esc_html_e( 'IPO Date', 'ipo-bulletin' ); ?></th>
									<th><?php esc_html_e( 'IPO Size', 'ipo-bulletin' ); ?></th>
								</tr>
							</thead>
							<tbody>
								<?php foreach ( $panel['rows'] as $row ) : ?>
									<tr>
										<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $row['name'] ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>"><?php echo esc_html( $row['name'] ); ?> <span class="news-dot">📰</span></td>
										<td><?php echo esc_html( ipob_format_date_range( $row['open_date'], $row['close_date'] ) ); ?></td>
										<td class="num"><?php echo esc_html( $row['issue_size'] ? $row['issue_size'] : '—' ); ?></td>
									</tr>
								<?php endforeach; ?>
							</tbody>
						</table>
						</div>
					<?php endif; ?>
					<a href="<?php echo esc_url( $panel['link'] ); ?>" class="view-more-link">
						<?php
						/* translators: %s: "mainboard ipos" or "sme ipos" */
						printf( esc_html__( 'View all %s', 'ipo-bulletin' ), esc_html( $panel['label'] ) );
						?> —
					</a>
				</div>
			<?php endforeach; ?>
		</div>
		<p class="pulse-note"><?php esc_html_e( 'GMP is informal, unregulated market sentiment. Verify issue and listing details in the company\'s RHP and exchange notices before acting.', 'ipo-bulletin' ); ?></p>
	<?php
}

/** Small date-range formatter shared by the upcoming panels — "16-18 Sep" style. */
function ipob_format_date_range( $open_date, $close_date ) {
	if ( ! $open_date && ! $close_date ) return '—';
	if ( $open_date && $close_date ) {
		$o = strtotime( $open_date );
		$c = strtotime( $close_date );
		if ( $o && $c ) {
			return date_i18n( 'j', $o ) . '-' . date_i18n( 'j M', $c );
		}
	}
	$single = $open_date ? $open_date : $close_date;
	$t = strtotime( $single );
	return $t ? date_i18n( 'j M', $t ) : esc_html( $single );
}

/** Small single-date formatter — "18 Sep" style, used for Opens/Listing date columns. Returns '—' if empty/unparseable. */
function ipob_format_single_date( $date ) {
	if ( ! $date ) return '—';
	$t = strtotime( $date );
	return $t ? date_i18n( 'j M', $t ) : esc_html( $date );
}

/**
 * ---------- Homepage hero: Live IPO Subscription Status ----------
 * Replaces the previous "Every IPO move, tracked" hero entirely, per site
 * owner request, adapted from the Stitch "Live IPO Subscription Status
 * Today" reference screen. Everything shown here is real and computed from
 * data we actually have.
 *
 * Deliberately NOT included, because we have no genuine free source for it:
 * QIB / NII(HNI) / Retail category-wise subscription breakdown, a
 * historical-subscription-vs-listing-gain correlation table (would need a
 * persisted database of past bid data we don't keep), and a per-category
 * "quota demand heatmap". The reference screen's most distinctive numbers
 * are exactly these — faking them would be the wrong tradeoff on a
 * financial site. What IS real here: total (all-category) subscription per
 * IPO, which day of its bidding window it's on, and live counts/filters.
 */
function ipob_render_subscription_hero_section() {
	$rows = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	$open = array_values( array_filter( (array) $rows, function( $r ) { return strtolower( $r['status'] ) === 'open'; } ) );

	$today_ts = strtotime( current_time( 'Y-m-d' ) );
	$mainboard_count = count( array_filter( $open, function( $r ) { return $r['board'] === 'mainboard'; } ) );
	$sme_count = count( $open ) - $mainboard_count;
	$closing_today = array_filter( $open, function( $r ) use ( $today_ts ) {
		return $r['close_date'] && strtotime( $r['close_date'] ) === $today_ts;
	} );
	$oversubscribed = array_filter( $open, function( $r ) { return $r['subscription'] !== null && (float) $r['subscription'] >= 1; } );

	$sub_values = array_filter( array_map( function( $r ) { return $r['subscription']; }, $open ), function( $v ) { return $v !== null; } );
	$avg_sub = ! empty( $sub_values ) ? array_sum( $sub_values ) / count( $sub_values ) : null;
	$top_sub = null;
	foreach ( $open as $r ) {
		if ( $r['subscription'] === null ) continue;
		if ( ! $top_sub || $r['subscription'] > $top_sub['subscription'] ) $top_sub = $r;
	}

	// Nearest cut-off countdown: earliest close date among open IPOs closing
	// today, counted down to 5:00 PM IST (the standard NSE/BSE bidding
	// close time) — a genuine, if approximate, real-time figure.
	$countdown = null;
	if ( ! empty( $closing_today ) ) {
		$cutoff_ts = strtotime( current_time( 'Y-m-d' ) . ' 17:00:00' );
		$now_ts = current_time( 'timestamp' );
		if ( $cutoff_ts > $now_ts ) $countdown = $cutoff_ts - $now_ts;
	}
	?>
	<section class="hero sub-hero">
		<div class="hero-inner">
			<div class="sub-hero-top">
				<div>
					<span class="sub-hero-eyebrow"><?php esc_html_e( 'PRIMARY TERMINAL', 'ipo-bulletin' ); ?></span>
					<h1><?php esc_html_e( 'Live IPO Subscription Status Today: Day-wise Bidding & Quota Demand', 'ipo-bulletin' ); ?></h1>
					<p><?php esc_html_e( 'Total (all-category) bid subscription for every open IPO, tracked by which day of its bidding window it is on — from real IPO data, refreshed hourly.', 'ipo-bulletin' ); ?></p>
				</div>
				<?php if ( $countdown ) : ?>
					<div class="sub-hero-countdown">
						<span class="sub-hero-countdown-label"><?php esc_html_e( 'CUT-OFF TODAY 5:00 PM IST', 'ipo-bulletin' ); ?></span>
						<span class="sub-hero-countdown-value"><?php echo esc_html( sprintf( '%dh %dm', floor( $countdown / 3600 ), floor( ( $countdown % 3600 ) / 60 ) ) ); ?></span>
					</div>
				<?php endif; ?>
			</div>

			<nav class="filter-bar" aria-label="<?php esc_attr_e( 'Filter open IPOs', 'ipo-bulletin' ); ?>">
				<button class="filter-btn active" data-sub-filter="all"><?php echo esc_html( sprintf( __( 'Consolidated All (%d)', 'ipo-bulletin' ), count( $open ) ) ); ?></button>
				<button class="filter-btn" data-sub-filter="mainboard"><?php echo esc_html( sprintf( __( 'Mainboard (%d)', 'ipo-bulletin' ), $mainboard_count ) ); ?></button>
				<button class="filter-btn" data-sub-filter="sme"><?php echo esc_html( sprintf( __( 'SME Emerge (%d)', 'ipo-bulletin' ), $sme_count ) ); ?></button>
				<button class="filter-btn" data-sub-filter="closing-today"><?php echo esc_html( sprintf( __( 'Closing Today (%d)', 'ipo-bulletin' ), count( $closing_today ) ) ); ?></button>
				<button class="filter-btn" data-sub-filter="oversubscribed"><?php echo esc_html( sprintf( __( 'Over-subscribed >1.0x (%d)', 'ipo-bulletin' ), count( $oversubscribed ) ) ); ?></button>
			</div>

			<div class="hero-kpi-grid" style="margin-top:16px;">
				<div class="hero-kpi">
					<div class="hero-kpi-label"><?php esc_html_e( 'OPEN IPOS TRACKED', 'ipo-bulletin' ); ?></div>
					<div class="hero-kpi-value"><?php echo esc_html( count( $open ) ); ?></div>
					<div class="hero-kpi-sub"><?php echo esc_html( $mainboard_count ); ?> <?php esc_html_e( 'Mainboard', 'ipo-bulletin' ); ?>, <?php echo esc_html( $sme_count ); ?> <?php esc_html_e( 'SME', 'ipo-bulletin' ); ?></div>
				</div>
				<div class="hero-kpi">
					<div class="hero-kpi-label"><?php esc_html_e( 'AVERAGE SUBSCRIPTION', 'ipo-bulletin' ); ?></div>
					<div class="hero-kpi-value"><?php echo $avg_sub !== null ? esc_html( number_format( $avg_sub, 2 ) . 'x' ) : '—'; ?></div>
					<div class="hero-kpi-sub"><?php esc_html_e( 'across all open issues', 'ipo-bulletin' ); ?></div>
				</div>
				<div class="hero-kpi">
					<div class="hero-kpi-label"><?php esc_html_e( 'HIGHEST SUBSCRIBED', 'ipo-bulletin' ); ?></div>
					<?php if ( $top_sub ) : ?>
						<div class="hero-kpi-value up"><?php echo esc_html( number_format( $top_sub['subscription'], 2 ) ); ?>x</div>
						<div class="hero-kpi-sub truncate"><?php echo esc_html( $top_sub['name'] ); ?></div>
					<?php else : ?><div class="hero-kpi-value">—</div><?php endif; ?>
				</div>
				<div class="hero-kpi">
					<div class="hero-kpi-label"><?php esc_html_e( 'CLOSING TODAY', 'ipo-bulletin' ); ?></div>
					<div class="hero-kpi-value <?php echo count( $closing_today ) > 0 ? 'down' : ''; ?>"><?php echo esc_html( count( $closing_today ) ); ?></div>
					<div class="hero-kpi-sub"><?php esc_html_e( 'bidding window ends by 5 PM', 'ipo-bulletin' ); ?></div>
				</div>
			</div>

			<div class="hero-cta" id="subscribe">
				<form action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>" method="post">
					<input type="hidden" name="action" value="ipob_subscribe">
					<input type="text" name="ipob_hp_check" value="" style="display:none !important;" tabindex="-1" autocomplete="off">
					<input type="email" name="ipob_email" placeholder="you@email.com" required>
					<button type="submit"><?php esc_html_e( 'Get daily updates', 'ipo-bulletin' ); ?></button>
				</form>
			</div>
			<?php if ( isset( $_GET['subscribed'] ) ) : ?>
				<p style="color:<?php echo $_GET['subscribed'] === '1' ? '#16A34A' : '#DC2626'; ?>;font-size:13.5px;margin-top:-14px;margin-bottom:14px;">
					<?php
					if ( $_GET['subscribed'] === '1' ) {
						echo esc_html__( "You're subscribed. Check your inbox for confirmation.", 'ipo-bulletin' );
					} elseif ( $_GET['subscribed'] === 'invalid_domain' ) {
						echo esc_html__( 'Please enter an active, deliverable email address.', 'ipo-bulletin' );
					} else {
						echo esc_html__( 'Please enter a valid email.', 'ipo-bulletin' );
					}
					?>
				</p>
			<?php endif; ?>
		</div>

		<?php
		$ticker_items = function_exists( 'ipob_get_ticker_feed_items' ) ? ipob_get_ticker_feed_items() : array();
		?>
		<div class="ticker-wrap">
			<div class="ticker-head"><span class="ticker-flame" aria-hidden="true">🔥</span> <?php esc_html_e( 'Latest GMP', 'ipo-bulletin' ); ?></div>
			<?php if ( ! empty( $ticker_items ) ) : ?>
				<div class="ticker-track">
					<div class="ticker">
						<?php
						$markup = '';
						foreach ( $ticker_items as $item ) {
							$arrow = ( $item['trend'] === 'down' ) ? '▼' : '▲';
							$board_tag = ! empty( $item['board'] ) ? '<span class="ticker-board">' . esc_html( ucfirst( $item['board'] ) ) . '</span>' : '';
							$markup .= '<span class="ticker-item">'
								. '<b class="ticker-name">' . esc_html( $item['label'] ) . '</b>'
								. $board_tag
								. '<b class="num ' . esc_attr( $item['trend'] ) . '">' . $arrow . ' ' . esc_html( $item['value'] ) . '</b>'
								. '</span>';
						}
						echo $markup . $markup;
						?>
					</div>
				</div>
			<?php else : ?>
				<p class="ticker-empty"><?php esc_html_e( 'No live GMP data right now — this refreshes automatically every hour or so once a source has fresh numbers.', 'ipo-bulletin' ); ?></p>
			<?php endif; ?>
		</div>
	</section>

	<div class="full-width-modules">
		<section class="sub-matrix-section">
			<div class="section-head">
				<h2><?php esc_html_e( 'Day-wise Subscription Matrix', 'ipo-bulletin' ); ?></h2>
				<span class="meta"><?php esc_html_e( 'Total subscription per issue, by day of bidding window', 'ipo-bulletin' ); ?></span>
			</div>
			<div class="table-controls" style="margin-bottom:14px;">
				<input type="search" id="ipob-table-search" placeholder="<?php esc_attr_e( 'Search by company name…', 'ipo-bulletin' ); ?>" class="ipob-search-input">
			</div>
			<?php if ( empty( $open ) ) : ?>
				<div class="watch-empty"><p><?php esc_html_e( 'No IPOs are currently open for subscription.', 'ipo-bulletin' ); ?></p></div>
			<?php else : ?>
				<div class="watch-table-wrap">
					<table class="watch-table watch-table--wide" id="ipob-searchable-table" data-sub-table="1">
						<thead>
							<tr>
								<th><?php esc_html_e( 'Company', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Segment', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Bidding Day', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'QIB', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'NII', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Retail', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Total Subscription', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Closes', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Status', 'ipo-bulletin' ); ?></th>
								<th><?php esc_html_e( 'Actions', 'ipo-bulletin' ); ?></th>
							</tr>
						</thead>
						<tbody>
							<?php foreach ( $open as $row ) :
								$day_label = '—';
								if ( $row['open_date'] && $row['close_date'] ) {
									$o = strtotime( $row['open_date'] ); $c = strtotime( $row['close_date'] );
									if ( $o && $c && $c >= $o ) {
										$total_days = round( ( $c - $o ) / DAY_IN_SECONDS ) + 1;
										$day_num = round( ( $today_ts - $o ) / DAY_IN_SECONDS ) + 1;
										$day_num = max( 1, min( $total_days, $day_num ) );
										$day_label = sprintf( __( 'Day %1$d of %2$d', 'ipo-bulletin' ), $day_num, $total_days );
									}
								}
								$is_closing_today = $row['close_date'] && strtotime( $row['close_date'] ) === $today_ts;
								$sub_class = $row['subscription'] !== null && $row['subscription'] >= 1 ? 'up' : '';

								// Real category-wise data from NSE where available — see
								// ipob_get_category_subscription() for the full honesty
								// notes on this endpoint. Shows "—" per category when NSE
								// doesn't return it, rather than estimating.
								$cat_data = function_exists( 'ipob_get_category_subscription' ) ? ipob_get_category_subscription( $row['symbol'] ?? '' ) : null;
								$qib = $nii = $retail = null;
								if ( $cat_data ) {
									foreach ( $cat_data as $cat_row ) {
										$name = strtolower( $cat_row['category'] );
										if ( false !== strpos( $name, 'qib' ) ) $qib = $cat_row['subscription'];
										elseif ( false !== strpos( $name, 'nii' ) || false !== strpos( $name, 'hni' ) || false !== strpos( $name, 'non-institutional' ) ) $nii = $cat_row['subscription'];
										elseif ( false !== strpos( $name, 'retail' ) || false !== strpos( $name, 'individual' ) ) $retail = $cat_row['subscription'];
									}
								}
								?>
								<tr data-board="<?php echo esc_attr( $row['board'] ); ?>" data-closing-today="<?php echo $is_closing_today ? '1' : '0'; ?>" data-oversubscribed="<?php echo ( $row['subscription'] !== null && $row['subscription'] >= 1 ) ? '1' : '0'; ?>">
									<td class="watch-name"><?php echo esc_html( $row['name'] ); ?></td>
									<td><span class="watch-status status-<?php echo esc_attr( $row['board'] ); ?>"><?php echo esc_html( ucfirst( $row['board'] ) ); ?></span></td>
									<td><?php echo esc_html( $day_label ); ?></td>
									<td class="num <?php echo $qib !== null && $qib >= 1 ? 'up' : ''; ?>"><?php echo $qib !== null ? esc_html( number_format( $qib, 2 ) . 'x' ) : '—'; ?></td>
									<td class="num <?php echo $nii !== null && $nii >= 1 ? 'up' : ''; ?>"><?php echo $nii !== null ? esc_html( number_format( $nii, 2 ) . 'x' ) : '—'; ?></td>
									<td class="num <?php echo $retail !== null && $retail >= 1 ? 'up' : ''; ?>"><?php echo $retail !== null ? esc_html( number_format( $retail, 2 ) . 'x' ) : '—'; ?></td>
									<td class="num <?php echo esc_attr( $sub_class ); ?>"><?php echo $row['subscription'] !== null ? esc_html( number_format( $row['subscription'], 2 ) . 'x' ) : '—'; ?></td>
									<td><?php echo esc_html( function_exists( 'ipob_format_single_date' ) ? ipob_format_single_date( $row['close_date'] ) : $row['close_date'] ); ?></td>
									<td><span class="watch-status <?php echo $is_closing_today ? 'status-upcoming' : 'status-open'; ?>"><?php echo $is_closing_today ? esc_html__( 'Closes Today', 'ipo-bulletin' ) : esc_html__( 'Open · Active', 'ipo-bulletin' ); ?></span></td>
									<td><a href="https://www.bseindia.com/investors/appli_check.aspx" target="_blank" rel="noopener" class="view-more-link" style="font-size:12px;"><?php esc_html_e( 'Check Status', 'ipo-bulletin' ); ?></a></td>
								</tr>
							<?php endforeach; ?>
						</tbody>
					</table>
				</div>
				<p class="pulse-note"><?php esc_html_e( 'QIB / NII / Retail figures are fetched live from NSE where available — NSE sometimes blocks automated requests, in which case those columns show "—" for that IPO rather than an estimate. Total Subscription is always real regardless.', 'ipo-bulletin' ); ?></p>
			<?php endif; ?>
		</section>

		<section class="sub-quota-info">
			<div class="section-head">
				<h2><?php esc_html_e( 'SEBI Quota Reservation Rules', 'ipo-bulletin' ); ?></h2>
				<span class="meta"><?php esc_html_e( 'Structural rules, not live data — accurate regardless of today\'s date', 'ipo-bulletin' ); ?></span>
			</div>
			<div class="quota-rule-grid">
				<div class="quota-rule-card">
					<b><?php esc_html_e( 'QIB Quota: Minimum 50%', 'ipo-bulletin' ); ?></b>
					<p><?php esc_html_e( 'Mutual Funds, Foreign Portfolio Investors, insurance companies and pension funds. Up to 60% via anchor allocation; margin funding isn\'t permitted.', 'ipo-bulletin' ); ?></p>
				</div>
				<div class="quota-rule-card">
					<b><?php esc_html_e( 'NII / HNI Quota: 15%', 'ipo-bulletin' ); ?></b>
					<p><?php esc_html_e( 'Split into Big HNI (bNII, 2/3 of quota, above ₹10L) and Small HNI (sNII, 1/3, ₹2L–₹10L). Fully margin-funded.', 'ipo-bulletin' ); ?></p>
				</div>
				<div class="quota-rule-card">
					<b><?php esc_html_e( 'Retail Individual (RII): 35%', 'ipo-bulletin' ); ?></b>
					<p><?php esc_html_e( 'Individual investors and HUFs. Application value capped at ₹2,00,000. Allotted via computerized lottery when oversubscribed.', 'ipo-bulletin' ); ?></p>
				</div>
			</div>
		</section>

		<?php
		// FAQ — static, accurate regulatory/mechanics content, same standard
		// as other pages on the site.
		$sub_faqs = array(
			array(
				'q' => __( 'How do subscription multiples affect retail allotment probability?', 'ipo-bulletin' ),
				'a' => __( "Under SEBI's proportionate retail allotment framework, when the Retail Individual (RII) quota is oversubscribed (>1.0x), allotment is executed via a computerized lottery. An individual applying for a single minimum lot has exactly a 1-in-N (1/oversubscription) probability of securing an allotment, irrespective of maximum bid size.", 'ipo-bulletin' ),
			),
			array(
				'q' => __( 'What is the structural difference between Big HNI (bNII) and Small HNI (sNII)?', 'ipo-bulletin' ),
				'a' => __( "SEBI splits the 15% Non-Institutional Investor (NII) category: sNII (1/3 of quota, 5% of issue) is reserved for bids between ₹2 Lakhs and ₹10 Lakhs, allotted via a retail-style lottery. bNII (2/3 of quota, 10% of issue) is reserved above ₹10 Lakhs — higher subscription numbers in bNII directly increase NBFC IPO funding break-even costs.", 'ipo-bulletin' ),
			),
			array(
				'q' => __( 'Is Grey Market Premium (GMP) recognized or tracked by SEBI or the exchanges?', 'ipo-bulletin' ),
				'a' => __( 'No. Grey Market Premium is an unregulated sentiment metric derived from informal over-the-counter conversations between private individuals — it is not recognized or tracked by SEBI, NSE, or BSE, and is not indicative of future performance. Review the official Red Herring Prospectus (RHP) before making any investment decision.', 'ipo-bulletin' ),
			),
		);
		?>
		<section class="sub-faq-section">
			<div class="section-head">
				<h2><?php esc_html_e( 'Frequently Asked Questions: Primary Bidding & Subscriptions', 'ipo-bulletin' ); ?></h2>
			</div>
			<div class="faq-grid">
				<?php foreach ( $sub_faqs as $faq ) : ?>
					<details class="faq-item">
						<summary><?php echo esc_html( $faq['q'] ); ?></summary>
						<p><?php echo esc_html( $faq['a'] ); ?></p>
					</details>
				<?php endforeach; ?>
			</div>
		</section>
	</div>
	<?php
}

/**
 * ---------- IPO Allotment Status + RTA/Registrar Directory (merged) ----------
 * Combined into one section per site owner request. The instant-check link
 * stays a single, honest link to BSE's official public portal — the one
 * genuinely public, no-login tool covering both NSE- and BSE-listed issues.
 * Below it, a directory of real RTA companies and their real public portal
 * links — no fabricated "live" status or "% market share", since we don't
 * monitor any of that.
 */
function ipob_render_allotment_status_section() {
	$registrars = array(
		array(
			'name' => 'Link Intime (MUFG Intime)',
			'url'  => 'https://in.mpms.mufg.com/Initial_Offer/public-issues.html',
			'desc' => 'Direct Public Issues Form',
		),
		array(
			'name' => 'KFin Technologies Ltd',
			'url'  => 'https://ris.kfintech.com/ipostatus/',
			'desc' => 'Direct Multi-Server Portal',
		),
		array(
			'name' => 'Bigshare Services Pvt Ltd',
			'url'  => 'https://ipo.bigshareonline.com/ipo_status.html',
			'desc' => 'Direct Application Query',
		),
		array(
			'name' => 'Cameo Corporate Services',
			'url'  => 'https://ipo.cameoindia.com/',
			'desc' => 'Direct Allotment Search',
		),
		array(
			'name' => 'Skyline Financial Services',
			'url'  => 'https://www.skylinerta.com/ipo.php',
			'desc' => 'Direct IPO Search Portal',
		),
		array(
			'name' => 'MAS Services Limited',
			'url'  => 'https://www.masserv.com/opt.asp',
			'desc' => 'Direct Investor Query Form',
		),
		array(
			'name' => 'Purva Sharegistry (India)',
			'url'  => 'https://purvashare.com/investor-service/ipo-query',
			'desc' => 'Direct IPO Query Portal',
		),
		array(
			'name' => 'Integrated Registry Management',
			'url'  => 'https://ipostatus.integratedregistry.in/',
			'desc' => 'Direct Allotment Checker',
		),
	);
	?>
	<section class="allotment-section" id="allotment-status" style="margin-top:16px;">
		<div class="allotment-exchange-grid" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:16px; margin-bottom:28px;">
			<div class="allotment-card" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:20px;">
				<h3 style="font-size:16px; font-weight:700; margin-bottom:8px; color:var(--text-main);">BSE India Application Status</h3>
				<p style="font-size:13px; color:var(--text-muted); margin-bottom:16px; line-height:1.5;">Check allotment across all BSE-listed equity and SME issues using PAN or Application Number.</p>
				<a href="https://www.bseindia.com/investors/appli_check.aspx" target="_blank" rel="noopener" class="portal-btn" style="display:inline-block; padding:8px 16px; background:var(--brand-accent); color:#ffffff; font-weight:600; text-decoration:none; border-radius:6px; font-size:13px;">Open BSE Portal ↗</a>
			</div>
			<div class="allotment-card" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:20px;">
				<h3 style="font-size:16px; font-weight:700; margin-bottom:8px; color:var(--text-main);">NSE Application &amp; Bid Verification</h3>
				<p style="font-size:13px; color:var(--text-muted); margin-bottom:16px; line-height:1.5;">Direct verification for NSE Mainboard and NSE Emerge SME IPO investor applications.</p>
				<a href="https://www.nseindia.com/products/dynaContent/equities/ipos/ipo_login.jsp" target="_blank" rel="noopener" class="portal-btn" style="display:inline-block; padding:8px 16px; background:#1e293b; color:#38bdf8; border:1px solid #38bdf8; font-weight:600; text-decoration:none; border-radius:6px; font-size:13px;">Open NSE Portal ↗</a>
			</div>
		</div>

		<h3 class="allotment-sub-head" style="font-size:18px; font-weight:700; margin:24px 0 12px; color:var(--text-main);"><?php esc_html_e( 'Official Registrar Allotment Portals', 'ipo-bulletin' ); ?></h3>
		<p style="font-size:13px; color:var(--text-muted); margin-bottom:16px;">Direct verified portals for all SEBI-registered IPO Registrars and Share Transfer Agents (RTAs):</p>

		<div class="ipob-table-wrapper">
			<table class="ipob-table registrar-table" id="ipob-registrar-table">
				<thead>
					<tr>
						<th>Registrar / RTA</th>
						<th>Portal Description</th>
						<th style="text-align:right;">Direct Access</th>
					</tr>
				</thead>
				<tbody>
					<?php foreach ( $registrars as $r ) : ?>
						<tr class="registrar-card">
							<td class="reg-name"><strong><?php echo esc_html( $r['name'] ); ?></strong></td>
							<td class="reg-desc" style="color:var(--text-muted); font-size:13px;"><?php echo esc_html( $r['desc'] ); ?></td>
							<td class="reg-action" style="text-align:right;">
								<a href="<?php echo esc_url( $r['url'] ); ?>" target="_blank" rel="noopener" class="portal-btn btn-registrar-check" style="display:inline-block; padding:6px 14px; background:var(--brand-accent); color:#ffffff; font-size:12px; font-weight:600; text-decoration:none; border-radius:4px; white-space:nowrap;">Check Status ↗</a>
							</td>
						</tr>
					<?php endforeach; ?>
				</tbody>
			</table>
		</div>
	</section>
	<?php
}

/**
 * ---------- Post-Listing Returns Heatmap (unused, kept for reference) ----------
 * Removed from the homepage per site owner request — the same real data is
 * still fully available on the dedicated Listing Performance page. Left
 * defined here rather than deleted in case it's wanted again later.
 */
function ipob_render_post_listing_heatmap() {
	$listed = class_exists( 'IPOB_Data' ) ? (array) IPOB_Data::get_calendar_data( 'listed' ) : array();
	$rows = array();
	foreach ( $listed as $ipo ) {
		$symbol = strtoupper( $ipo['symbol'] ?? '' );
		if ( ! $symbol ) continue;
		$perf = function_exists( 'ipob_get_ipo_performance' ) ? ipob_get_ipo_performance( $symbol, $ipo['issuePrice'] ?? null ) : null;
		if ( ! $perf || $perf['listing_gain'] === null ) continue;
		$rows[] = array(
			'name'         => $ipo['companyName'] ?? $symbol,
			'listing_date' => $ipo['listingDate'] ?? '',
			'issue_price'  => $ipo['issuePrice'] ?? null,
			'ltp'          => $perf['ltp'],
			'gain'         => $perf['listing_gain'],
			'high52'       => $perf['week52_high'],
			'low52'        => $perf['week52_low'],
		);
	}
	usort( $rows, function( $a, $b ) { return strtotime( $b['listing_date'] ?: '0' ) <=> strtotime( $a['listing_date'] ?: '0' ); } );
	$rows = array_slice( $rows, 0, 4 );
	if ( empty( $rows ) ) return;
	?>
	<div class="pulse-panel">
		<div class="section-head">
			<h2>📈 <?php esc_html_e( 'Post-Listing Returns Heatmap', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'LTP vs issue price', 'ipo-bulletin' ); ?></span>
		</div>
		<?php foreach ( $rows as $r ) : ?>
			<div class="heatmap-row">
				<div class="heatmap-name"><?php echo esc_html( $r['name'] ); ?><span class="meta"> · <?php esc_html_e( 'Listed', 'ipo-bulletin' ); ?> <?php echo esc_html( function_exists( 'ipob_format_single_date' ) ? ipob_format_single_date( $r['listing_date'] ) : $r['listing_date'] ); ?></span></div>
				<div class="heatmap-gain num <?php echo $r['gain'] >= 0 ? 'up' : 'down'; ?>"><?php echo $r['gain'] >= 0 ? '▲ +' : '▼ '; ?><?php echo esc_html( number_format( $r['gain'], 2 ) ); ?>%</div>
				<div class="heatmap-meta">
					<span><?php esc_html_e( 'Issue', 'ipo-bulletin' ); ?> ₹<?php echo esc_html( number_format( $r['issue_price'], 2 ) ); ?></span>
					<span><?php esc_html_e( 'LTP', 'ipo-bulletin' ); ?> ₹<?php echo esc_html( number_format( $r['ltp'], 2 ) ); ?></span>
					<span><?php esc_html_e( '52W', 'ipo-bulletin' ); ?> ₹<?php echo esc_html( number_format( $r['low52'], 0 ) ); ?>–<?php echo esc_html( number_format( $r['high52'], 0 ) ); ?></span>
				</div>
			</div>
		<?php endforeach; ?>
		<a href="<?php echo esc_url( home_url( '/listing-performance/' ) ); ?>" class="view-more-link"><?php esc_html_e( 'Full listing performance matrix', 'ipo-bulletin' ); ?> —</a>
	</div>
	<?php
}

/**
 * ---------- Registrar Directory (unused, kept for reference) ----------
 * Merged into ipob_render_allotment_status_section() above per site owner
 * request. Left defined here in case it's wanted as a standalone section
 * again later.
 */
function ipob_render_registrar_directory() {
	$registrars = array(
		array( 'name' => 'Link Intime (MUFG Intime)', 'url' => 'https://in.mpms.mufg.com/Initial_Offer/public-issues.html' ),
		array( 'name' => 'KFin Technologies Ltd', 'url' => 'https://ris.kfintech.com/ipostatus/' ),
		array( 'name' => 'Bigshare Services Pvt Ltd', 'url' => 'https://ipo.bigshareonline.com/ipo_status.html' ),
		array( 'name' => 'Cameo Corporate Services', 'url' => 'https://ipo.cameoindia.com/' ),
		array( 'name' => 'Skyline Financial Services', 'url' => 'https://www.skylinerta.com/ipo.php' ),
		array( 'name' => 'MAS Services Limited', 'url' => 'https://www.masserv.com/opt.asp' ),
		array( 'name' => 'Purva Sharegistry (India)', 'url' => 'https://purvashare.com/investor-service/ipo-query' ),
		array( 'name' => 'Integrated Registry Management', 'url' => 'https://ipostatus.integratedregistry.in/' ),
	);
	?>
	<section class="registrar-directory">
		<div class="section-head">
			<h2><?php esc_html_e( 'RTA / Registrar Directory', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'Direct links to official registrar portals', 'ipo-bulletin' ); ?></span>
		</div>
		<div class="registrar-grid">
			<?php foreach ( $registrars as $r ) : ?>
				<a href="<?php echo esc_url( $r['url'] ); ?>" target="_blank" rel="noopener" class="registrar-card">
					<span><?php echo esc_html( $r['name'] ); ?></span>
					<span class="registrar-link">Visit portal ↗</span>
				</a>
			<?php endforeach; ?>
		</div>
	</section>
	<?php
}

/**
 * ---------- Hero KPI stat row ----------
 * Four quick-glance stats for the top of the homepage, inspired by the
 * "Midnight Capital Intelligence" design system. Every number here is real,
 * computed from data we already have — no fabricated metrics (no "avg
 * anchor demand" or similar, since we have no real source for those).
 */
function ipob_render_hero_kpis() {
	$rows = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	$open = array_values( array_filter( (array) $rows, function( $r ) { return strtolower( $r['status'] ) === 'open'; } ) );
	$mainboard_open = count( array_filter( $open, function( $r ) { return $r['board'] === 'mainboard'; } ) );
	$sme_open = count( $open ) - $mainboard_open;

	// Top GMP among open IPOs right now.
	$top_gmp = null;
	foreach ( $open as $r ) {
		if ( $r['gmp_percent'] === null ) continue;
		if ( ! $top_gmp || $r['gmp_percent'] > $top_gmp['gmp_percent'] ) $top_gmp = $r;
	}

	// Top listing-day gain among recently listed IPOs (reuses the same
	// performance lookup the Listed tab itself uses).
	$listed = class_exists( 'IPOB_Data' ) ? (array) IPOB_Data::get_calendar_data( 'listed' ) : array();
	$top_listing = null;
	foreach ( array_slice( $listed, 0, 15 ) as $ipo ) {
		$symbol = strtoupper( $ipo['symbol'] ?? '' );
		if ( ! $symbol ) continue;
		$perf = function_exists( 'ipob_get_ipo_performance' ) ? ipob_get_ipo_performance( $symbol, $ipo['issuePrice'] ?? null ) : null;
		if ( ! $perf || $perf['listing_gain'] === null ) continue;
		if ( ! $top_listing || $perf['listing_gain'] > $top_listing['gain'] ) {
			$top_listing = array( 'name' => $ipo['companyName'] ?? $symbol, 'gain' => $perf['listing_gain'] );
		}
	}

	// India VIX — genuinely fetchable via Yahoo Finance, same helper used elsewhere.
	$ticker = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();
	$vix = ( isset( $ticker['INDIA VIX'] ) && '—' !== $ticker['INDIA VIX']['value'] ) ? $ticker['INDIA VIX'] : null;
	?>
	<div class="hero-kpi-grid">
		<div class="hero-kpi">
			<div class="hero-kpi-label"><?php esc_html_e( 'OPEN IPOS NOW', 'ipo-bulletin' ); ?> <span class="hero-kpi-dot"></span></div>
			<div class="hero-kpi-value"><?php echo esc_html( count( $open ) ); ?> <span class="hero-kpi-sub">(<?php echo esc_html( $mainboard_open ); ?> Main, <?php echo esc_html( $sme_open ); ?> SME)</span></div>
		</div>
		<div class="hero-kpi">
			<div class="hero-kpi-label"><?php esc_html_e( 'TOP GMP PREMIUM', 'ipo-bulletin' ); ?></div>
			<?php if ( $top_gmp ) : ?>
				<div class="hero-kpi-value up">+<?php echo esc_html( $top_gmp['gmp_percent'] ); ?>%</div>
				<div class="hero-kpi-sub truncate"><?php echo esc_html( $top_gmp['name'] ); ?></div>
			<?php else : ?>
				<div class="hero-kpi-value">—</div>
			<?php endif; ?>
		</div>
		<div class="hero-kpi">
			<div class="hero-kpi-label"><?php esc_html_e( 'TOP LISTING POP', 'ipo-bulletin' ); ?></div>
			<?php if ( $top_listing ) : ?>
				<div class="hero-kpi-value <?php echo $top_listing['gain'] >= 0 ? 'up' : 'down'; ?>"><?php echo $top_listing['gain'] >= 0 ? '+' : ''; ?><?php echo esc_html( number_format( $top_listing['gain'], 2 ) ); ?>%</div>
				<div class="hero-kpi-sub truncate"><?php echo esc_html( $top_listing['name'] ); ?></div>
			<?php else : ?>
				<div class="hero-kpi-value">—</div>
			<?php endif; ?>
		</div>
		<div class="hero-kpi">
			<div class="hero-kpi-label"><?php esc_html_e( 'INDIA VIX', 'ipo-bulletin' ); ?></div>
			<?php if ( $vix ) : ?>
				<div class="hero-kpi-value"><?php echo esc_html( number_format( $vix['value'], 2 ) ); ?></div>
				<div class="hero-kpi-sub <?php echo $vix['change_pct'] < 0 ? 'down' : 'up'; ?>"><?php echo $vix['change_pct'] >= 0 ? '+' : ''; ?><?php echo esc_html( number_format( $vix['change_pct'], 2 ) ); ?>%</div>
			<?php else : ?>
				<div class="hero-kpi-value">—</div>
			<?php endif; ?>
		</div>
	</div>
	<?php
}

/**
 * ---------- Open IPOs with live GMP (hover/tap reveals the data source) ----------
 * Every IPO currently open for application in the market — i.e. live and
 * bookable right now, not just "announced". Shows up to 8 on the homepage
 * with a "View all live IPOs" link through to the full list.
 */
function ipob_render_open_ipos_content() {
	$rows = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	$open_rows = array_values( array_filter( (array) $rows, function( $r ) { return strtolower( $r['status'] ) === 'open'; } ) );

	// Most-subscribed first — that's the "hottest" signal for a live IPO right now.
	// IPOs with no subscription figure yet sort to the end rather than the top.
	usort( $open_rows, function( $a, $b ) {
		$sa = $a['subscription'] !== null ? (float) $a['subscription'] : -1;
		$sb = $b['subscription'] !== null ? (float) $b['subscription'] : -1;
		return $sb <=> $sa;
	} );

	// Nothing open right now — Recently Listed is the more useful thing to show
	// than an empty panel, so fall back to it with a clear note why.
	if ( empty( $open_rows ) ) {
		?>
		<p class="pulse-note" style="margin-bottom:14px;"><?php esc_html_e( 'No IPOs are currently open for subscription — showing recently listed IPOs instead.', 'ipo-bulletin' ); ?></p>
		<?php
		ipob_render_listed_ipos_content();
		return;
	}

	$shown = array_slice( $open_rows, 0, 8 );
	?>
		<?php if ( empty( $shown ) ) : ?>
			<div class="watch-empty"><p><?php esc_html_e( 'No IPOs are currently open for subscription.', 'ipo-bulletin' ); ?></p></div>
		<?php else : ?>
			<div class="watch-table-wrap">
				<table class="watch-table watch-table--wide">
					<thead>
						<tr>
							<th><?php esc_html_e( 'Company', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Price band', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Opens', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Closes', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Listing date', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'GMP', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Est. gain', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Subscription', 'ipo-bulletin' ); ?></th>
						</tr>
					</thead>
					<tbody>
						<?php foreach ( $shown as $row ) : ?>
							<tr>
								<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $row['name'] ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>">
									<?php echo esc_html( $row['name'] ); ?> <span class="news-dot">📰</span>
									<?php if ( ! empty( $row['close_date'] ) && strtotime( $row['close_date'] ) < current_time( 'timestamp' ) ) : ?>
										<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>" class="allotment-link" onclick="event.stopPropagation();">
											<?php esc_html_e( 'Check Allotment ↗', 'ipo-bulletin' ); ?>
										</a>
									<?php endif; ?>
								</td>
								<td class="num"><?php echo esc_html( $row['price_band'] ? $row['price_band'] : '—' ); ?></td>
								<td><?php echo esc_html( ipob_format_single_date( $row['open_date'] ) ); ?></td>
								<td><?php echo esc_html( ipob_format_single_date( $row['close_date'] ) ); ?></td>
								<td><?php echo esc_html( ipob_format_single_date( $row['listing_date'] ) ); ?></td>
								<td class="num">
									<?php if ( $row['gmp'] !== null ) : ?>
										<span class="gmp-value" tabindex="0"
											data-tooltip="<?php echo esc_attr( sprintf( __( 'Source: %s (unofficial grey-market tracker) · refreshed every few hours', 'ipo-bulletin' ), $row['gmp_source'] ? $row['gmp_source'] : 'IPO Guru' ) ); ?>">
											₹<?php echo esc_html( $row['gmp'] ); ?> <span class="gmp-info">ⓘ</span>
										</span>
									<?php else : ?>—<?php endif; ?>
								</td>
								<td class="num <?php echo ( $row['gmp_percent'] !== null && $row['gmp_percent'] < 0 ) ? 'down' : 'up'; ?>">
									<?php echo $row['gmp_percent'] !== null ? esc_html( number_format( (float) $row['gmp_percent'], 2 ) . '%' ) : '—'; ?>
								</td>
								<td class="num"><?php echo $row['subscription'] !== null ? esc_html( number_format( (float) $row['subscription'], 2 ) . 'x' ) : '—'; ?></td>
							</tr>
						<?php endforeach; ?>
					</tbody>
				</table>
			</div>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="view-more-link">
				<?php echo esc_html( sprintf( __( 'View all %d open IPOs', 'ipo-bulletin' ), count( $open_rows ) ) ); ?> —
			</a>
			<p class="pulse-note"><?php esc_html_e( 'Grey market premium (GMP) is unofficial, unregulated sentiment data — not a guaranteed indicator of listing price.', 'ipo-bulletin' ); ?></p>
		<?php endif; ?>
	<?php
}

/**
 * ---------- IPO GMP updates: cross-source comparison panel ----------
 * For every open or upcoming IPO that has a GMP reading from more than one
 * source, shows both readings side by side so readers can sanity-check one
 * tracker against another rather than trusting a single number blindly.
 * Genuinely reflects whichever sources are configured (IPO Guru + the
 * ipoalerts.in GMP add-on) — if only one source is live, it plainly says so
 * instead of fabricating a second figure.
 */
function ipob_render_gmp_updates_content() {
	$rows = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	$rows = array_values( array_filter( (array) $rows, function( $r ) {
		return in_array( strtolower( $r['status'] ), array( 'open', 'upcoming' ), true ) && ( $r['gmp'] !== null || $r['gmp2'] !== null );
	} ) );
	$shown = array_slice( $rows, 0, 8 );
	?>
		<?php if ( empty( $shown ) ) : ?>
			<div class="watch-empty"><p><?php esc_html_e( 'GMP updates will appear here once a source is configured under Settings > IPO Bulletin API.', 'ipo-bulletin' ); ?></p></div>
		<?php else : ?>
			<div class="watch-table-wrap">
				<table class="watch-table watch-table--wide">
					<thead>
						<tr>
							<th><?php esc_html_e( 'Company', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Segment', 'ipo-bulletin' ); ?></th>
							<th><?php echo esc_html( $shown[0]['gmp_source'] ? $shown[0]['gmp_source'] : __( 'Primary GMP', 'ipo-bulletin' ) ); ?></th>
							<th><?php esc_html_e( 'Secondary Quote', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Opens', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Listing date', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Status', 'ipo-bulletin' ); ?></th>
						</tr>
					</thead>
					<tbody>
						<?php foreach ( $shown as $row ) : ?>
							<tr>
								<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $row['name'] ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>"><?php echo esc_html( $row['name'] ); ?> <span class="news-dot">📰</span></td>
								<td><span class="watch-status status-<?php echo esc_attr( $row['board'] ); ?>"><?php echo esc_html( ucfirst( $row['board'] ) ); ?></span></td>
								<td class="num">
									<?php if ( $row['gmp'] !== null ) : ?>
										<span class="gmp-cell">
											<span class="gmp-amount">₹<?php echo esc_html( $row['gmp'] ); ?></span>
											<?php if ( $row['gmp_percent'] !== null ) : ?>
												<span class="gmp-pct <?php echo $row['gmp_percent'] < 0 ? 'down' : 'up'; ?>"><?php echo esc_html( $row['gmp_percent'] ); ?>%</span>
											<?php endif; ?>
										</span>
									<?php else : ?>—<?php endif; ?>
								</td>
								<td class="num">
									<?php if ( $row['gmp2'] !== null ) : ?>
										<span class="gmp-cell">
											<span class="gmp-amount">₹<?php echo esc_html( $row['gmp2'] ); ?></span>
											<?php if ( $row['gmp2_percent'] !== null ) : ?>
												<span class="gmp-pct <?php echo $row['gmp2_percent'] < 0 ? 'down' : 'up'; ?>"><?php echo esc_html( $row['gmp2_percent'] ); ?>%</span>
											<?php endif; ?>
										</span>
									<?php else : ?>—<?php endif; ?>
								</td>
								<td><?php echo esc_html( ipob_format_single_date( $row['open_date'] ) ); ?></td>
								<td><?php echo esc_html( ipob_format_single_date( $row['listing_date'] ) ); ?></td>
								<td><span class="watch-status status-<?php echo esc_attr( strtolower( $row['status'] ) ); ?>"><?php echo esc_html( ucfirst( $row['status'] ) ); ?></span></td>
							</tr>
						<?php endforeach; ?>
					</tbody>
				</table>
			</div>
			<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" class="view-more-link"><?php esc_html_e( 'See all GMP updates', 'ipo-bulletin' ); ?> —</a>
			<p class="pulse-note"><?php esc_html_e( 'Both columns are unofficial grey-market trackers, not exchange data. Where only one source is configured, the other column shows a dash rather than a fabricated figure.', 'ipo-bulletin' ); ?></p>
		<?php endif; ?>
	<?php
}

/**
 * ---------- Recently listed IPOs: CoinMarketCap-style performance cards ----------
 * One card per listed IPO with a 1D/10D/30D/1Y toggle (client-side, all
 * ranges are pre-rendered and swapped with CSS/JS — no extra requests).
 */
function ipob_render_listed_ipos_content() {
	$all_listed = class_exists( 'IPOB_Data' ) ? (array) IPOB_Data::get_calendar_data( 'listed' ) : array();

	// Sort newest-listed first so widening the window (below) still shows
	// the most recent ones when we have to reach further back for a minimum count.
	usort( $all_listed, function( $a, $b ) {
		return strtotime( $b['listingDate'] ?? '0' ) <=> strtotime( $a['listingDate'] ?? '0' );
	} );

	// Start with the last 30 days; if that yields fewer than 6, widen the
	// window (60, then 90, then 180 days) until we reach 6 or run out of data —
	// "recently listed" should show a real minimum, not go empty just because
	// this particular month has been quiet.
	$listed = array();
	foreach ( array( 30, 60, 90, 180 ) as $days ) {
		$cutoff = strtotime( "-{$days} days" );
		$listed = array_values( array_filter( $all_listed, function( $ipo ) use ( $cutoff ) {
			$d = $ipo['listingDate'] ?? '';
			return $d && strtotime( $d ) >= $cutoff;
		} ) );
		if ( count( $listed ) >= 6 ) break;
	}
	// Still short of 6 even at 180 days? Just take the most recent ones available.
	if ( count( $listed ) < 6 && count( $all_listed ) > count( $listed ) ) {
		$listed = array_slice( $all_listed, 0, 6 );
	}

	$total_listed = count( $listed );
	$listed = array_slice( $listed, 0, 8 );
	?>
		<?php if ( empty( $listed ) ) : ?>
			<div class="watch-empty"><p><?php esc_html_e( 'No recently listed IPOs to show yet.', 'ipo-bulletin' ); ?></p></div>
		<?php else : ?>
			<div class="listed-grid">
				<?php foreach ( $listed as $ipo ) :
					$name        = $ipo['companyName'] ?? ( $ipo['name'] ?? 'Unnamed IPO' );
					$symbol      = strtoupper( $ipo['symbol'] ?? '' );
					$issue_price = $ipo['issuePrice'] ?? null;
					if ( ! $symbol ) continue;
					$perf = ipob_get_ipo_performance( $symbol, $issue_price );
					if ( ! $perf ) continue;
					$gain_class = $perf['listing_gain'] !== null && $perf['listing_gain'] < 0 ? 'down' : 'up';
				?>
					<article class="ipo-card" data-symbol="<?php echo esc_attr( $symbol ); ?>">
						<header class="ipo-card-head ipob-newsable" data-company="<?php echo esc_attr( $name ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>">
							<b><?php echo esc_html( $name ); ?> <span class="news-dot">📰</span></b>
							<span class="meta"><?php echo esc_html( $symbol ); ?> · <?php esc_html_e( 'Listed', 'ipo-bulletin' ); ?> <?php echo esc_html( ipob_format_single_date( $ipo['listingDate'] ?? '' ) ); ?></span>
						</header>

						<div class="ipo-card-price">
							<span class="ltp">₹<?php echo esc_html( number_format( $perf['ltp'], 2 ) ); ?></span>
							<?php if ( $perf['listing_gain'] !== null ) : ?>
								<span class="num <?php echo esc_attr( $gain_class ); ?>">
									<?php echo $gain_class === 'up' ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $perf['listing_gain'] ), 2 ) ); ?>% <?php esc_html_e( 'vs issue price', 'ipo-bulletin' ); ?>
								</span>
							<?php endif; ?>
						</div>

						<div class="ipo-card-meta">
							<span><?php esc_html_e( 'Issue price', 'ipo-bulletin' ); ?>: <b>₹<?php echo esc_html( $issue_price ? number_format( (float) $issue_price, 2 ) : '—' ); ?></b></span>
							<span><?php esc_html_e( 'Listing date', 'ipo-bulletin' ); ?>: <b><?php echo esc_html( ipob_format_single_date( $ipo['listingDate'] ?? '' ) ); ?></b></span>
							<span><?php esc_html_e( '52w High', 'ipo-bulletin' ); ?>: <b>₹<?php echo esc_html( number_format( $perf['week52_high'], 2 ) ); ?></b></span>
							<span><?php esc_html_e( '52w Low', 'ipo-bulletin' ); ?>: <b>₹<?php echo esc_html( number_format( $perf['week52_low'], 2 ) ); ?></b></span>
						</div>

						<div class="ipo-range-toggle" role="group" aria-label="<?php esc_attr_e( 'Performance range', 'ipo-bulletin' ); ?>">
							<?php
							$range_labels = array( '1d' => '1D', '10d' => '10D', '30d' => '30D', '90d' => '90D' );
							$first = true;
							foreach ( $range_labels as $key => $label ) :
								$r = $perf['ranges'][ $key ] ?? null;
							?>
								<button class="range-btn <?php echo $first ? 'active' : ''; ?>"
									data-symbol="<?php echo esc_attr( $symbol ); ?>"
									data-range="<?php echo esc_attr( $key ); ?>"
									data-issue-price="<?php echo esc_attr( $issue_price ?? '' ); ?>"
									data-percent="<?php echo $r ? esc_attr( round( $r['percent'], 2 ) ) : ''; ?>">
									<?php echo esc_html( $label ); ?>
								</button>
							<?php $first = false; endforeach; ?>
						</div>
						<div class="ipo-range-result">
							<?php $r1 = $perf['ranges']['1d'] ?? null; ?>
							<span class="range-percent num <?php echo ( $r1 && $r1['percent'] < 0 ) ? 'down' : 'up'; ?>">
								<?php echo $r1 ? esc_html( ( $r1['percent'] >= 0 ? '+' : '' ) . number_format( $r1['percent'], 2 ) . '%' ) : esc_html__( 'No data', 'ipo-bulletin' ); ?>
							</span>
						</div>

						<?php
						// JSON-LD: plain factual summary for search + AI answer engines.
						$schema = array(
							'@context' => 'https://schema.org',
							'@type'    => 'FAQPage',
							'mainEntity' => array( array(
								'@type' => 'Question',
								'name'  => "What is the current share price of {$name} ({$symbol}) after its IPO listing?",
								'acceptedAnswer' => array(
									'@type' => 'Answer',
									'text'  => sprintf(
										'%1$s (%2$s) is currently trading at ₹%3$s. Its IPO issue price was ₹%4$s, a listing-day change of %5$s%%. Its 52-week high is ₹%6$s and 52-week low is ₹%7$s.',
										$name, $symbol,
										number_format( $perf['ltp'], 2 ),
										$issue_price ? number_format( (float) $issue_price, 2 ) : 'not available',
										$perf['listing_gain'] !== null ? number_format( $perf['listing_gain'], 2 ) : 'not available',
										number_format( $perf['week52_high'], 2 ),
										number_format( $perf['week52_low'], 2 )
									),
								),
							) ),
						);
						echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
						?>
					</article>
				<?php endforeach; ?>
			</div>
			<?php if ( $total_listed > 8 ) : ?>
				<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>" class="view-more-link"><?php esc_html_e( 'View all recently listed IPOs', 'ipo-bulletin' ); ?> —</a>
			<?php endif; ?>
			<p class="pulse-note"><?php esc_html_e( 'Prices via a free public market-data feed, typically delayed. Past performance is not indicative of future results.', 'ipo-bulletin' ); ?></p>
		<?php endif; ?>
	<?php
}

/** ---------- Global Indices — full-width homepage section ---------- */
function ipob_render_global_indices_section() {
	$indices = function_exists( 'ipob_get_global_indices' ) ? ipob_get_global_indices() : array();
	?>
	<section class="global-indices-section">
		<div class="section-head">
			<h2><?php esc_html_e( 'Global indices', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( "How world markets are trading", 'ipo-bulletin' ); ?></span>
		</div>
		<?php if ( empty( $indices ) ) : ?>
			<div class="watch-empty"><p><?php esc_html_e( 'Global index data is unavailable right now — this refreshes automatically every few minutes.', 'ipo-bulletin' ); ?></p></div>
		<?php else : ?>
			<div class="quote-grid">
				<?php foreach ( $indices as $label => $q ) :
					$up = $q['change_pct'] >= 0;
				?>
					<div class="quote-card">
						<span class="quote-label"><?php echo esc_html( $label ); ?></span>
						<span class="quote-value"><?php echo esc_html( number_format( (float) $q['value'], 2 ) ); ?></span>
						<span class="num <?php echo $up ? 'up' : 'down'; ?>"><?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $q['change_pct'] ), 2 ) ); ?>%</span>
					</div>
				<?php endforeach; ?>
			</div>
			<a href="<?php echo esc_url( home_url( '/global-indices/' ) ); ?>" class="view-more-link"><?php esc_html_e( 'More indices', 'ipo-bulletin' ); ?> —</a>
		<?php endif; ?>
	</section>
	<?php
}

/** ---------- Cryptocurrencies — full-width homepage section ---------- */
function ipob_render_crypto_section() {
	$crypto = function_exists( 'ipob_get_crypto_quotes' ) ? ipob_get_crypto_quotes() : array();
	?>
	<section class="crypto-section">
		<div class="section-head">
			<h2><?php esc_html_e( 'Cryptocurrencies', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'Top coins by market cap', 'ipo-bulletin' ); ?></span>
		</div>
		<?php if ( empty( $crypto ) ) : ?>
			<div class="watch-empty"><p><?php esc_html_e( 'Crypto data is unavailable right now — this refreshes automatically every few minutes.', 'ipo-bulletin' ); ?></p></div>
		<?php else : ?>
			<div class="quote-grid">
				<?php foreach ( $crypto as $label => $q ) :
					$up = $q['change_pct'] >= 0;
				?>
					<div class="quote-card ipob-newsable" data-company="<?php echo esc_attr( $label ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>">
						<span class="quote-label"><?php echo esc_html( $label ); ?> <span class="news-dot">📰</span></span>
						<span class="quote-value">$<?php echo esc_html( number_format( (float) $q['value'], 2 ) ); ?></span>
						<span class="num <?php echo $up ? 'up' : 'down'; ?>"><?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $q['change_pct'] ), 2 ) ); ?>%</span>
					</div>
				<?php endforeach; ?>
			</div>
			<a href="<?php echo esc_url( home_url( '/cryptocurrencies/' ) ); ?>" class="view-more-link"><?php esc_html_e( 'More cryptocurrencies', 'ipo-bulletin' ); ?> —</a>
		<?php endif; ?>
	</section>
	<?php
}

/**
 * ---------- Unified IPO tabs section ----------
 * One card, four tabs — Upcoming IPOs / Open IPOs · Live GMP / IPO GMP
 * updates / Recently listed IPOs — replacing what used to be four separate
 * stacked homepage sections. Only the active tab's panel is visible at a
 * time (toggled client-side in assets/js/main.js); all four panels are
 * rendered server-side up front so there's no extra request when switching.
 * Fully keyboard-operable (arrow keys move focus between tabs, matching the
 * WAI-ARIA tabs pattern) and collapses to a horizontally-scrollable tab bar
 * on narrow/mobile screens rather than wrapping or overlapping.
 */
function ipob_render_ipo_tabs_section() {
	$tabs = array(
		'open' => array(
			'label'    => __( 'Open IPOs · Live GMP', 'ipo-bulletin' ),
			'short'    => __( 'Open', 'ipo-bulletin' ),
			'icon'     => '🟢',
			'callback' => 'ipob_render_open_ipos_content',
		),
		'upcoming' => array(
			'label'    => __( 'Upcoming IPOs', 'ipo-bulletin' ),
			'short'    => __( 'Upcoming', 'ipo-bulletin' ),
			'icon'     => '📅',
			'callback' => 'ipob_render_upcoming_ipos_content',
		),
		'gmp' => array(
			'label'    => __( 'IPO GMP updates', 'ipo-bulletin' ),
			'short'    => __( 'GMP Updates', 'ipo-bulletin' ),
			'icon'     => '📊',
			'callback' => 'ipob_render_gmp_updates_content',
		),
		'listed' => array(
			'label'    => __( 'Recently listed IPOs', 'ipo-bulletin' ),
			'short'    => __( 'Listed', 'ipo-bulletin' ),
			'icon'     => '🏁',
			'callback' => 'ipob_render_listed_ipos_content',
		),
	);
	?>
	<section class="ipo-tabs-section" aria-label="<?php esc_attr_e( 'IPO feeds', 'ipo-bulletin' ); ?>">
		<div class="ipo-tab-bar" role="group" aria-label="<?php esc_attr_e( 'Choose an IPO feed', 'ipo-bulletin' ); ?>">
			<?php $i = 0; foreach ( $tabs as $key => $tab ) : $active = ( 0 === $i ); ?>
				<button
					type="button"
					class="ipo-tab-btn<?php echo $active ? ' is-active' : ''; ?>"
					id="ipo-tab-btn-<?php echo esc_attr( $key ); ?>"
					role="tab"
					aria-selected="<?php echo $active ? 'true' : 'false'; ?>"
					aria-controls="ipo-tab-panel-<?php echo esc_attr( $key ); ?>"
					tabindex="<?php echo $active ? '0' : '-1'; ?>"
					data-tab="<?php echo esc_attr( $key ); ?>"
				>
					<span class="ipo-tab-icon" aria-hidden="true"><?php echo esc_html( $tab['icon'] ); ?></span>
					<span class="ipo-tab-label-full"><?php echo esc_html( $tab['label'] ); ?></span>
					<span class="ipo-tab-label-short"><?php echo esc_html( $tab['short'] ); ?></span>
				</button>
			<?php $i++; endforeach; ?>
		</div>
		<div class="ipo-tab-panels">
			<?php $i = 0; foreach ( $tabs as $key => $tab ) : $active = ( 0 === $i ); ?>
				<div
					class="ipo-tab-panel<?php echo $active ? ' is-active' : ''; ?>"
					id="ipo-tab-panel-<?php echo esc_attr( $key ); ?>"
					role="tabpanel"
					aria-labelledby="ipo-tab-btn-<?php echo esc_attr( $key ); ?>"
					<?php if ( ! $active ) : ?>hidden<?php endif; ?>
				>
					<?php call_user_func( $tab['callback'] ); ?>
				</div>
			<?php $i++; endforeach; ?>
		</div>
	</section>
	<?php
}
