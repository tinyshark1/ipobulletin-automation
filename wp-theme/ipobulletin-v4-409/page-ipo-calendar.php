<?php
/**
 * Template Name: IPO Calendar
 *
 * Four count tiles + four tables from ONE list (ipob_all_issues()), bucketed by
 * ipob_issue_status(). Includes SME issues. Tile numbers always equal table rows.
 * N27: Strict bucketing (Listed, Closed, Open, Upcoming), drop dateless from tables,
 * render-time exclusions, cell fallback to "To be announced", and collapsed pipeline block.
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$all = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();

// ONE pass: bucket every row into exactly one of four tables via the status function.
$buckets = array(
	'open'        => array(),  // Currently open: open_date <= today <= close_date
	'awaiting'    => array(),  // Awaiting listing: closed but not yet listed
	'listed'      => array(),  // Listed: listing_date <= today
	'upcoming'    => array(),  // Upcoming: opens strictly in the future (IST)
);
$pipeline_rows = array();

foreach ( $all as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;

	// N27: Apply exclusion list at render time
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) {
		continue;
	}

	// N27: Drop rows without any date from all four tables into collapsed pipeline block
	$has_any_date = ( ! empty( $r['open_date'] ) || ! empty( $r['close_date'] ) || ! empty( $r['listing_date'] ) );
	if ( ! $has_any_date || ! empty( $r['pipeline'] ) ) {
		$pipeline_rows[] = $r;
		continue;
	}

	$status = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : 'Upcoming';
	switch ( $status ) {
		case 'Open':
			$buckets['open'][] = $r;
			break;
		case 'Recently closed':
		case 'Allotment out':
		case 'Closed':
			$buckets['awaiting'][] = $r;
			break;
		case 'Recently listed':
		case 'Listed':
			$buckets['listed'][] = $r;
			break;
		case 'Upcoming':
		default:
			// Strictly future open date required for Upcoming table
			if ( ! empty( $r['open_date'] ) ) {
				$buckets['upcoming'][] = $r;
			} else {
				$pipeline_rows[] = $r;
			}
			break;
	}
}

// Sort each bucket: open by close_date desc, awaiting by close_date desc, listed by listing_date desc, upcoming by open_date asc
usort( $buckets['open'],      function ( $a, $b ) { return strcmp( (string) ( $b['close_date'] ?? '' ), (string) ( $a['close_date'] ?? '' ) ); } );
usort( $buckets['awaiting'],  function ( $a, $b ) { return strcmp( (string) ( $b['close_date'] ?? '' ), (string) ( $a['close_date'] ?? '' ) ); } );
usort( $buckets['listed'],    function ( $a, $b ) { return strcmp( (string) ( $b['listing_date'] ?? '' ), (string) ( $a['listing_date'] ?? '' ) ); } );
usort( $buckets['upcoming'],  function ( $a, $b ) { return strcmp( (string) ( $a['open_date'] ?? '' ), (string) ( $b['open_date'] ?? '' ) ); } );

$tiles = array(
	'open'     => array( 'label' => 'Currently open',   'subtitle' => 'Active bidding window today', 'tile_class' => 'badge-board open' ),
	'awaiting' => array( 'label' => 'Awaiting listing', 'subtitle' => 'Closed, not yet listed',      'tile_class' => 'badge-board awaiting' ),
	'listed'   => array( 'label' => 'Recent listings',  'subtitle' => 'Listed issues',               'tile_class' => 'badge-board listed' ),
	'upcoming' => array( 'label' => 'Upcoming',         'subtitle' => 'Opens in the future',          'tile_class' => 'badge-board upcoming' ),
);
?>
<main class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Primary Market Schedule</span>
		<h1 class="hero-title">IPO Calendar <?php echo esc_html( gmdate( 'Y' ) ); ?>: Bidding, Allotment &amp; Listing Dates</h1>
		<p class="hero-sub">
			Comprehensive schedule of active, upcoming, and recently closed IPOs across Mainboard and SME segments. Dates, price bands, and issue sizes update as prospectuses are filed.
		</p>
	</header>

	<?php
	$render_table = function ( $rows, $show_listing = true ) {
		if ( empty( $rows ) ) {
			$ist_date = function_exists( 'date_i18n' ) ? date_i18n( 'j M Y' ) : gmdate( 'j M Y' );
			if ( isset( $GLOBALS['current_calendar_key'] ) && 'open' === $GLOBALS['current_calendar_key'] ) {
				echo '<p class="post-meta-date" style="padding:12px 14px; background:var(--bg-surface); border:1px solid var(--border-light); border-radius:8px;">No IPOs have an active bidding window today (' . esc_html( $ist_date ) . ').</p>';
			} else {
				echo '<p class="post-meta-date">No issues in this category right now.</p>';
			}
			return;
		}
		echo '<div style="overflow-x:auto; -webkit-overflow-scrolling:touch; border:1px solid var(--border-light); border-radius:12px;">';
		echo '<table class="ipob-table" style="width:100%; border-collapse:collapse; font-size:14px;">';
		echo '<thead><tr style="text-align:left; position:sticky; top:0; background:var(--bg-surface, #fff);">';
		echo '<th style="padding:10px 12px;">Company</th>';
		echo '<th style="padding:10px 12px;">Board</th>';
		echo '<th style="padding:10px 12px;">Price band</th>';
		echo '<th style="padding:10px 12px;">Issue size</th>';
		echo '<th style="padding:10px 12px;">Close</th>';
		echo '<th style="padding:10px 12px;">Subscription</th>';
		echo '<th style="padding:10px 12px;">GMP (unofficial)</th>';
		if ( $show_listing ) {
			echo '<th style="padding:10px 12px;">Allotment</th>';
			echo '<th style="padding:10px 12px;">Listing</th>';
		}
		echo '</tr></thead><tbody>';
		foreach ( $rows as $r ) {
			$price_band_text = ! empty( $r['price_band'] ) ? $r['price_band'] : 'To be announced';
			$issue_size_text = ( ! empty( $r['issue_size'] ) && '—' !== $r['issue_size'] ) ? ( function_exists( 'ipob_format_issue_size' ) ? ipob_format_issue_size( $r['issue_size'] ) : $r['issue_size'] ) : 'To be announced';
			$close_text      = function_exists( 'ipob_short_date' ) ? ( ipob_short_date( $r['close_date'] ?? '' ) ?: 'To be announced' ) : ( ! empty( $r['close_date'] ) ? $r['close_date'] : 'To be announced' );

			echo '<tr style="border-top:1px solid var(--border-light);">';
			echo '<td style="padding:10px 12px;"><strong>' . ( function_exists( 'ipob_hub_link_html' ) ? ipob_hub_link_html( $r['name'] ?? '', $r['slug'] ?? '' ) : esc_html( $r['name'] ?? '' ) ) . '</strong></td>';
			echo '<td style="padding:10px 12px;"><span class="badge-board ' . esc_attr( strtolower( $r['board'] ?? 'mainboard' ) ) . '">' . esc_html( 'sme' === strtolower( (string) ( $r['board'] ?? '' ) ) ? 'SME' : 'Mainboard' ) . '</span></td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( $price_band_text ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( $issue_size_text ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( $close_text ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $r['subscription'] ?? null ) : '—' ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $r['gmp'] ?? null ) : 'No quote yet' ) . '</td>';
			if ( $show_listing ) {
				$allot_val = ! empty( $r['allotment_date'] )
					? ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $r['allotment_date'] ) : $r['allotment_date'] )
					: ( ! empty( $r['allotment_date_expected'] )
						? ( ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $r['allotment_date_expected'] ) : $r['allotment_date_expected'] ) . ' (Expected)' )
						: 'To be announced' );
				$list_val  = ! empty( $r['listing_date'] )
					? ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $r['listing_date'] ) : $r['listing_date'] )
					: ( ! empty( $r['listing_date_expected'] )
						? ( ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $r['listing_date_expected'] ) : $r['listing_date_expected'] ) . ' (Expected)' )
						: 'To be announced' );
				echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( $allot_val ) . '</td>';
				echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( $list_val ) . '</td>';
			}
			echo '</tr>';
		}
		echo '</tbody></table>';
		echo '</div>';
	};
	?>

	<?php foreach ( array( 'open', 'awaiting', 'listed', 'upcoming' ) as $key ) : ?>
		<?php $GLOBALS['current_calendar_key'] = $key; ?>
		<?php $rows = $buckets[ $key ]; ?>
		<?php $tile = $tiles[ $key ]; ?>
		<div class="ipob-calendar-section" style="margin-bottom:32px;">
			<div style="display:flex; align-items:baseline; gap:12px; margin-bottom:12px;">
				<span class="badge-teal" style="font-size:12px; text-transform:uppercase;"><?php echo esc_html( $tile['label'] ); ?></span>
				<span class="post-meta-date" style="font-size:14px;"><?php echo esc_html( $tile['subtitle'] ); ?></span>
				<span class="badge-board <?php echo esc_attr( $tile['tile_class'] ); ?>" style="margin-left:auto; font-size:13px;"><?php echo (int) count( $rows ); ?> issue<?php echo 1 === count( $rows ) ? '' : 's'; ?></span>
			</div>
			<?php $render_table( $rows, 'open' !== $key ); ?>
		</div>
	<?php endforeach; ?>

	<?php if ( ! empty( $pipeline_rows ) ) : ?>
	<div class="ipob-calendar-section" style="margin-bottom:32px;">
		<details style="border:1px solid var(--border-light); border-radius:8px; padding:12px 16px; background:var(--bg-surface, #fff);">
			<summary style="cursor:pointer; font-weight:600; font-size:14px; color:var(--text-main);">
				Pipeline (dates not announced) (<?php echo (int) min( 15, count( $pipeline_rows ) ); ?>)
			</summary>
			<p class="post-meta-date" style="margin:8px 0 12px;">Draft prospectuses filed with SEBI/exchanges. Dates and price bands will be announced once registered.</p>
			<ul style="margin:0; padding-left:20px; font-size:13px; line-height:1.8; color:var(--text-muted);">
				<?php foreach ( array_slice( $pipeline_rows, 0, 15 ) as $p ) : ?>
					<li><strong><?php echo ipob_hub_link_html( $p['name'] ?? '', $p['slug'] ?? '' ); ?></strong> (<?php echo esc_html( $p['board'] ?? 'Mainboard' ); ?>) — Price band: <?php echo esc_html( $p['price_band'] ?? 'To be announced' ); ?></li>
				<?php endforeach; ?>
			</ul>
		</details>
	</div>
	<?php endif; ?>

</main>
<?php get_footer(); ?>
