<?php
/**
 * Template Name: IPO Calendar
 *
 * Four count tiles + four tables from ONE list (ipob_all_issues()), bucketed by
 * ipob_issue_status(). Includes SME issues. Tile numbers always equal table rows.
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$all = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();

// ONE pass: bucket every row into exactly one of four tables via the status function.
$buckets = array(
	'open'        => array(),  // Currently open: open_date <= today <= close_date
	'awaiting'    => array(),  // Awaiting listing: closed but not yet listed
	'listed'      => array(),  // Recently listed: listing_date <= today, within 30 days
	'upcoming'    => array(),  // Upcoming: opens in the future
);
foreach ( $all as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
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
			$buckets['listed'][] = $r;
			break;
		default:
			$buckets['upcoming'][] = $r;
			break;
	}
}

// Sort each bucket: open by close_date desc, awaiting by close_date desc, listed by listing_date desc, upcoming by open_date asc
usort( $buckets['open'],      function ( $a, $b ) { return strcmp( (string) ( $b['close_date'] ?? '' ), (string) ( $a['close_date'] ?? '' ) ); } );
usort( $buckets['awaiting'],  function ( $a, $b ) { return strcmp( (string) ( $b['close_date'] ?? '' ), (string) ( $a['close_date'] ?? '' ) ); } );
usort( $buckets['listed'],    function ( $a, $b ) { return strcmp( (string) ( $b['listing_date'] ?? '' ), (string) ( $a['listing_date'] ?? '' ) ); } );
usort( $buckets['upcoming'],  function ( $a, $b ) { return strcmp( (string) ( $a['open_date'] ?? '' ), (string) ( $b['open_date'] ?? '' ) ); } );

$tiles = array(
	'open'     => array( 'label' => 'Currently open',        'subtitle' => 'Active bidding window today', 'tile_class' => 'badge-board open' ),
	'awaiting' => array( 'label' => 'Awaiting listing',      'subtitle' => 'Closed, not yet listed',      'tile_class' => 'badge-board awaiting' ),
	'listed'   => array( 'label' => 'Recent listings',       'subtitle' => 'Listed in the last 30 days',   'tile_class' => 'badge-board listed' ),
	'upcoming' => array( 'label' => 'Upcoming',              'subtitle' => 'Opens in the future',          'tile_class' => 'badge-board upcoming' ),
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
			echo '<p class="post-meta-date">No issues in this category right now.</p>';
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
			echo '<tr style="border-top:1px solid var(--border-light);">';
			echo '<td style="padding:10px 12px;"><strong>' . ( function_exists( 'ipob_hub_link_html' ) ? ipob_hub_link_html( $r['name'] ?? '', $r['slug'] ?? '' ) : esc_html( $r['name'] ?? '' ) ) . '</strong></td>';
			echo '<td style="padding:10px 12px;"><span class="badge-board ' . esc_attr( strtolower( $r['board'] ?? 'mainboard' ) ) . '">' . esc_html( 'sme' === strtolower( (string) ( $r['board'] ?? '' ) ) ? 'SME' : 'Mainboard' ) . '</span></td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( $r['price_band'] ?? 'To be announced' ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( '' !== ( $r['issue_size'] ?? '' ) ? ( function_exists( 'ipob_format_issue_size' ) ? ipob_format_issue_size( $r['issue_size'] ) : $r['issue_size'] ) : 'To be announced' ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_short_date' ) ? ipob_short_date( $r['close_date'] ?? '' ) : ( $r['close_date'] ?? '' ) ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $r['subscription'] ?? null ) : '—' ) . '</td>';
			echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $r['gmp'] ?? null ) : 'No quote yet' ) . '</td>';
			if ( $show_listing ) {
				echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_short_date' ) ? ( ipob_short_date( $r['allotment_date'] ?? '' ) ?: 'To be announced' ) : ( $r['allotment_date'] ?? 'To be announced' ) ) . '</td>';
				echo '<td style="padding:10px 12px;" class="tnum">' . esc_html( function_exists( 'ipob_short_date' ) ? ( ipob_short_date( $r['listing_date'] ?? '' ) ?: 'To be announced' ) : ( $r['listing_date'] ?? 'To be announced' ) ) . '</td>';
			}
			echo '</tr>';
		}
		echo '</tbody></table>';
		echo '</div>';
	};
	?>

	<?php foreach ( array( 'open', 'awaiting', 'listed', 'upcoming' ) as $key ) : ?>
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

</main>
<?php get_footer(); 