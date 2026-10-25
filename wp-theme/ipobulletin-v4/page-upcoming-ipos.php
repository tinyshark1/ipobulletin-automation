<?php
/**
 * Template Name: Upcoming IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$current_year = gmdate( 'Y' );
$board = isset( $_GET['board'] ) && in_array( strtolower( $_GET['board'] ), array( 'mainboard', 'sme' ), true ) ? strtolower( $_GET['board'] ) : 'all';

$all_issues = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();

// N28 §10: Unified list, strictly future open date, recomputed counters, listed never upcoming
$today = function_exists( 'current_time' ) ? current_time( 'Y-m-d' ) : gmdate( 'Y-m-d' );
$scheduled_upcoming = array();
$pipeline_upcoming  = array();

foreach ( $all_issues as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_known_listed' ) && ipob_is_known_listed( $r['name'] ) ) continue;

	$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
	if ( 'Listed' === $st || 'Recently listed' === $st || 'Open' === $st || 'Closed' === $st || 'Recently closed' === $st || 'Allotment out' === $st ) {
		continue;
	}

	$open = substr( (string) ( $r['open_date'] ?? '' ), 0, 10 );
	// Strictly future open date required for scheduled Upcoming table
	if ( ! empty( $open ) && $open > $today && empty( $r['pipeline'] ) ) {
		$scheduled_upcoming[] = $r;
	} else {
		$pipeline_upcoming[] = $r;
	}
}

// Recompute counters for board segments
$count_all = count( $scheduled_upcoming );
$count_mainboard = count( array_filter( $scheduled_upcoming, function( $u ) {
	return 'mainboard' === strtolower( $u['board'] ?? 'mainboard' );
} ) );
$count_sme = count( array_filter( $scheduled_upcoming, function( $u ) {
	return 'sme' === strtolower( $u['board'] ?? '' );
} ) );

if ( 'all' !== $board ) {
	$scheduled_upcoming = array_values( array_filter( $scheduled_upcoming, function( $u ) use ( $board ) {
		$b = strtolower( $u['board'] ?? 'mainboard' );
		return $b === $board;
	} ) );
	$pipeline_upcoming = array_values( array_filter( $pipeline_upcoming, function( $u ) use ( $board ) {
		$b = strtolower( $u['board'] ?? 'mainboard' );
		return $b === $board;
	} ) );
}

$upcoming_ipos = $scheduled_upcoming;

// N29 §2: Live open bidding status line
$open_issues = array_filter( $all_issues, function( $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) return false;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) return false;
	if ( function_exists( 'ipob_is_known_listed' ) && ipob_is_known_listed( $r['name'] ) ) return false;
	$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
	return 'Open' === $st;
} );
$open_count = count( $open_issues );
$tz_ist = new DateTimeZone( 'Asia/Kolkata' );
$today_dt = new DateTime( 'now', $tz_ist );
$today_display = $today_dt->format( 'd M Y' );
?>

<div class="container" style="padding:24px 0;">
	<main class="feed" id="main-content" role="main">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Primary Market Calendar</span>
		<h1 class="hero-title">Upcoming IPOs <?php echo esc_html( $current_year ); ?>: Issue Dates, Price Bands &amp; Filings</h1>
		<p class="hero-sub">
			Comprehensive calendar of upcoming Mainboard and SME IPOs in India. Dates, price bands, and issue sizes update as prospectuses are filed.
		</p>
	</header>

	<div class="ipob-live-open-banner" style="margin-bottom:20px; padding:12px 16px; background:var(--bg-surface, #fff); border:1px solid var(--border-light, #e2e8f0); border-radius:8px;">
		<?php if ( $open_count > 0 ) : ?>
			<span style="font-weight:600; font-size:14px; color:var(--text-main);">
				<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" style="color:var(--brand-teal, #0d9488); text-decoration:none;">
					<?php echo esc_html( sprintf( '%d issue%s open for bidding today (%s, IST)', $open_count, 1 === $open_count ? '' : 's', $today_display ) ); ?> &rarr;
				</a>
			</span>
		<?php else : ?>
			<span style="font-size:14px; color:var(--text-muted);">
				<?php echo esc_html( sprintf( 'No IPOs have an active bidding window today (%s, IST).', $today_display ) ); ?>
			</span>
		<?php endif; ?>
	</div>

	<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
		<nav class="sub-nav-bar" style="margin:0; padding:0; background:transparent;" aria-label="Filter by segment">
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip <?php echo 'all' === $board ? 'active' : ''; ?>">All Segments (<?php echo (int) $count_all; ?>)</a>
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=mainboard' ) ); ?>" class="sub-nav-chip <?php echo 'mainboard' === $board ? 'active' : ''; ?>">Mainboard (<?php echo (int) $count_mainboard; ?>)</a>
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=sme' ) ); ?>" class="sub-nav-chip <?php echo 'sme' === $board ? 'active' : ''; ?>">SME Segment (<?php echo (int) $count_sme; ?>)</a>
		</nav>

		<input type="search" id="ipob-table-search" placeholder="Search upcoming companies…" class="ipob-search-input" style="padding:8px 14px; border:1px solid var(--border-color); border-radius:8px; width:100%; max-width:280px; font-size:13px;">
	</div>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table" id="ipob-searchable-table">
			<thead>
				<tr>
					<th>Company Name</th>
					<th>Board</th>
					<th>Issue dates (2026)</th>
					<th>Price Band</th>
					<th>Issue Size (₹ Cr)</th>
					<th>GMP (unofficial)</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $upcoming_ipos ) ) : ?>
					<?php foreach ( $upcoming_ipos as $u ) : ?>
					<tr>
						<td><strong><?php echo ipob_hub_link_html( $u['name'] ?? '', $u['slug'] ?? '' ); ?></strong></td>
						<td><span class="badge-board"><?php echo esc_html( $u['board'] ?? 'Mainboard' ); ?></span></td>
						<td class="tnum"><?php echo esc_html( function_exists( 'ipob_short_date' ) ? ( ipob_short_date( $u['open_date'] ?? '' ) ?: ( $u['dates'] ?? 'To be announced' ) ) : ( $u['dates'] ?? 'To be announced' ) ); ?></td>
						<td class="tnum"><?php echo esc_html( $u['price_band'] ?? 'To be announced' ); ?></td>
						<td class="tnum"><?php echo esc_html( '' !== ( $u['size'] ?? '' ) ? ( function_exists( 'ipob_format_crore' ) ? ipob_format_crore( $u['size'] ) : $u['size'] ) : 'To be announced' ); ?></td>
						<td class="tnum" style="color:var(--color-gain); font-weight:700;"><?php echo esc_html( function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $u['gmp'] ?? null ) : ( ( ! empty( $u['gmp'] ) && 'Estimating' !== $u['gmp'] && '0' !== (string) $u['gmp'] ) ? $u['gmp'] : 'No quote yet' ) ); ?></td>
					</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
							No upcoming public issues are currently scheduled for bidding in this segment.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>

	<?php if ( ! empty( $pipeline_upcoming ) ) : ?>
	<details style="margin-top:24px; border:1px solid var(--border-light); border-radius:8px; padding:12px 16px; background:var(--bg-surface, #fff);">
		<summary style="cursor:pointer; font-weight:600; font-size:14px; color:var(--text-main);">
			Pipeline (dates not announced) (<?php echo (int) min( 15, count( $pipeline_upcoming ) ); ?>)
		</summary>
		<p class="post-meta-date" style="margin:8px 0 12px;">Draft prospectuses filed with SEBI/exchanges. Confirmed dates appear once the Red Herring Prospectus (RHP) is registered.</p>
		<ul style="margin:0; padding-left:20px; font-size:13px; line-height:1.8; color:var(--text-muted);">
			<?php foreach ( array_slice( $pipeline_upcoming, 0, 15 ) as $p ) : ?>
				<li><strong><?php echo ipob_hub_link_html( $p['name'] ?? '', $p['slug'] ?? '' ); ?></strong> (<?php echo esc_html( $p['board'] ?? 'Mainboard' ); ?>) — Price band: <?php echo esc_html( $p['price_band'] ?? 'To be announced' ); ?></li>
			<?php endforeach; ?>
		</ul>
	</details>
	<?php endif; ?>

	<?php
	// N14: the page body used to print a second, stale copy of this table from post_content.
	// The live list is the only source of truth: the editor copy is shown only when we have no rows.
	// N29: Tables, KPI cards, and stale date strings are stripped at render time by ipob_editor_intro().
	$raw_content = get_post_field( 'post_content', get_the_ID() );
	$content = function_exists( 'ipob_editor_intro' ) ? ipob_editor_intro( $raw_content ) : '';
	if ( empty( $upcoming_ipos ) && '' !== trim( $content ) ) : ?>
		<div class="entry-content ipob-upcoming-ipos-editorial" style="margin-top:28px;">
			<?php echo apply_filters( 'the_content', $content ); ?>
		</div>
	<?php endif; ?>
	</main>
</div>

<?php get_footer(); ?>
