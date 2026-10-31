<?php
/**
 * Recently closed IPOs (Part 4): same card/table language as /open-ipos/, one data source, every row links to its hub.
 * Self-installing: functions.php creates this page once (ipob_pages_version guard).
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$rows = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();
$rows = function_exists( 'ipob_fallback_closed_listed' ) ? ipob_fallback_closed_listed( $rows ) : $rows;
$closed = array();
$seen_closed = array();
foreach ( $rows as $r ) {
	if ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
	if ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
	if ( 'Recently closed' === ipob_issue_status( $r ) || 'Closed' === ipob_issue_status( $r ) ) {
		$key = strtolower( trim( $r['slug'] ?? $r['name'] ) );
		if ( ! isset( $seen_closed[ $key ] ) ) {
			$seen_closed[ $key ] = true;
			$closed[] = $r;
		}
	}
}
usort( $closed, function ( $a, $b ) { return strcmp( (string) ( $b['close_date'] ?? '' ), (string) ( $a['close_date'] ?? '' ) ); } );
$store = function_exists( 'ipob_data_get' ) ? ipob_data_get() : array( 'updated_at' => '', 'generated_at' => '', 'age' => null );
$as_of     = '';
$is_stale  = false;
$feed_time = ! empty( $store['generated_at'] ) ? $store['generated_at'] : ( $store['updated_at'] ?? '' );
if ( ! empty( $feed_time ) ) {
	$tz_ist = new DateTimeZone( 'Asia/Kolkata' );
	$dt = new DateTime( $feed_time );
	$dt->setTimezone( $tz_ist );
	$as_of = $dt->format( 'j M Y, g:i a' ) . ' IST';
	$age = time() - $dt->getTimestamp();
	$is_stale = $age > 24 * HOUR_IN_SECONDS;
}
?>
<main class="container" style="padding-top:24px; padding-bottom:32px;">
	<div class="section-title-row" style="display:flex; justify-content:space-between; align-items:baseline; gap:12px; flex-wrap:wrap;">
		<h1 class="hero-title" style="margin:0;">Recently closed IPOs</h1>
		<span class="post-meta-date">
			<?php echo (int) count( $closed ); ?> issue<?php echo 1 === count( $closed ) ? '' : 's'; ?>
			<?php if ( $as_of ) : ?>
				· data as of <?php echo esc_html( $as_of ); ?>
				<?php if ( $is_stale ) : ?><strong style="color:var(--color-loss, #ef4444);"> — stale (data older than 24 hours)</strong><?php endif; ?>
			<?php endif; ?>
		</span>
	</div>
	<p class="hero-sub" style="max-width:760px;">Issues that closed in the last 30 days and have not listed yet. Allotment and listing dates update automatically.</p>

	<?php if ( empty( $closed ) ) : ?>
		<div class="empty-state-box"><p>No recently closed IPOs right now. <a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">See what is open now →</a></p></div>
	<?php else : ?>
	<div style="overflow-x:auto; -webkit-overflow-scrolling:touch; border:1px solid var(--border-light); border-radius:12px;">
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<thead>
				<tr style="text-align:left; position:sticky; top:0; background:var(--bg-surface, #fff);">
					<th style="padding:10px 12px;">Company</th>
					<th style="padding:10px 12px;">Board</th>
					<th style="padding:10px 12px;">Price band</th>
					<th style="padding:10px 12px;">Issue size</th>
					<th style="padding:10px 12px;">Closed</th>
					<th style="padding:10px 12px;">Subscription</th>
					<th style="padding:10px 12px;">GMP (unofficial)</th>
					<th style="padding:10px 12px;">Allotment</th>
					<th style="padding:10px 12px;">Listing</th>
				</tr>
			</thead>
			<tbody>
			<?php foreach ( $closed as $ipo ) : ?>
				<tr style="border-top:1px solid var(--border-light);">
					<td style="padding:10px 12px;"><strong><?php echo ipob_hub_link_html( $ipo['name'] ?? '', $ipo['slug'] ?? '' ); ?></strong></td>
					<td style="padding:10px 12px;"><span class="badge-board <?php echo esc_attr( strtolower( $ipo['board'] ?? 'mainboard' ) ); ?>"><?php echo esc_html( 'sme' === strtolower( (string) ( $ipo['board'] ?? '' ) ) ? 'SME' : 'Mainboard' ); ?></span></td>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( $ipo['price_band'] ?? 'To be announced' ); ?></td>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( '' !== ( $ipo['issue_size'] ?? '' ) ? ( function_exists( 'ipob_format_issue_size' ) ? ipob_format_issue_size( $ipo['issue_size'] ) : $ipo['issue_size'] ) : 'To be announced' ); ?></td>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( ipob_short_date( $ipo['close_date'] ?? '' ) ?: 'To be announced' ); ?></td>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $ipo['subscription'] ?? null ) : ( isset( $ipo['subscription'] ) ? $ipo['subscription'] . 'x' : '—' ) ); ?></td>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $ipo['gmp'] ?? null ) : 'No quote yet' ); ?></td>
					<?php
					$allot_disp = ! empty( $ipo['allotment_date'] )
						? ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['allotment_date'] ) : $ipo['allotment_date'] )
						: ( ! empty( $ipo['allotment_date_expected'] )
							? ( ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['allotment_date_expected'] ) : $ipo['allotment_date_expected'] ) . ' (Expected)' )
							: 'To be announced' );
					$list_disp  = ! empty( $ipo['listing_date'] )
						? ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['listing_date'] ) : $ipo['listing_date'] )
						: ( ! empty( $ipo['listing_date_expected'] )
							? ( ( function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['listing_date_expected'] ) : $ipo['listing_date_expected'] ) . ' (Expected)' )
							: 'To be announced' );
					?>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( $allot_disp ); ?></td>
					<td style="padding:10px 12px;" class="tnum"><?php echo esc_html( $list_disp ); ?></td>
				</tr>
			<?php endforeach; ?>
			</tbody>
		</table>
	</div>
	<p style="margin-top:10px;" class="post-meta-date">Tap a company name for its dates, allotment, GMP history and every update.</p>
	<?php endif; ?>
</main>
<?php get_footer();
