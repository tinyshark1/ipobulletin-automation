<?php
/**
 * Template Name: Upcoming IPOs
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$current_year = gmdate( 'Y' );
$board = isset( $_GET['board'] ) && in_array( strtolower( $_GET['board'] ), array( 'mainboard', 'sme' ), true ) ? strtolower( $_GET['board'] ) : 'all';

$all_issues = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();

// N26 §3: Separate scheduled upcoming IPOs (with open date) from unannounced pipeline
$scheduled_upcoming = array();
$pipeline_upcoming  = array();
foreach ( $all_issues as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
	$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : 'Upcoming';
	if ( 'Upcoming' !== $st ) {
		continue;
	}
	// Pipeline issues: dateless or explicitly flagged
	if ( ! empty( $r['pipeline'] ) || empty( $r['open_date'] ) ) {
		$pipeline_upcoming[] = $r;
	} else {
		$scheduled_upcoming[] = $r;
	}
}

if ( 'all' !== $board ) {
	$scheduled_upcoming = array_values( array_filter( $scheduled_upcoming, function( $u ) use ( $board ) {
		return strtolower( $u['board'] ?? '' ) === $board;
	} ) );
	$pipeline_upcoming = array_values( array_filter( $pipeline_upcoming, function( $u ) use ( $board ) {
		return strtolower( $u['board'] ?? '' ) === $board;
	} ) );
}

$upcoming_ipos = $scheduled_upcoming;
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

	<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
		<nav class="sub-nav-bar" style="margin:0; padding:0; background:transparent;" aria-label="Filter by segment">
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip <?php echo 'all' === $board ? 'active' : ''; ?>">All Segments</a>
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=mainboard' ) ); ?>" class="sub-nav-chip <?php echo 'mainboard' === $board ? 'active' : ''; ?>">Mainboard</a>
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=sme' ) ); ?>" class="sub-nav-chip <?php echo 'sme' === $board ? 'active' : ''; ?>">SME Segment</a>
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
							Official primary issue calendar currently updating. Check back shortly.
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
	$content = function_exists( 'ipob_editor_intro' ) ? ipob_editor_intro( get_post_field( 'post_content', get_the_ID() ) ) : '';
	if ( empty( $upcoming_ipos ) && '' !== trim( $content ) ) : ?>
		<div class="entry-content ipob-upcoming-ipos-auto" style="margin-top:28px;">
			<?php echo apply_filters( 'the_content', $content ); ?>
		</div>
	<?php endif; ?>
	</main>
</div>

<?php get_footer(); ?>
