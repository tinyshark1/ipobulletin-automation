<?php
/**
 * IPO Watch board — a CoinMarketCap/Nifty-Trader-style table of every open
 * and upcoming IPO with live GMP, price band and dates, pulled from the
 * merged API snapshot (IPOB_Data::get_merged_snapshot()).
 */

if ( ! defined( 'ABSPATH' ) ) exit;

function ipob_render_ipo_watch() {
	$rows = class_exists( 'IPOB_Data' ) ? IPOB_Data::get_merged_snapshot() : array();
	?>
	<section class="ipo-watch">
		<div class="section-head">
			<h2><?php esc_html_e( 'IPO watch', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'Live Grey Market Sentiment & Exchange Data', 'ipo-bulletin' ); ?></span>
		</div>

		<?php if ( empty( $rows ) ) : ?>
			<div class="watch-empty">
				<p><?php esc_html_e( 'Live data will appear here once your API key is added under Settings > IPO Bulletin API.', 'ipo-bulletin' ); ?></p>
			</div>
		<?php else : ?>
			<div class="watch-table-wrap">
				<table class="watch-table">
					<thead>
						<tr>
							<th><?php esc_html_e( 'Company', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Price band', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'GMP', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Est. gain', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Subscription', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Closes', 'ipo-bulletin' ); ?></th>
							<th><?php esc_html_e( 'Status', 'ipo-bulletin' ); ?></th>
						</tr>
					</thead>
					<tbody>
						<?php foreach ( $rows as $row ) : ?>
							<tr>
								<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $row['name'] ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>"><?php echo esc_html( $row['name'] ); ?> <span class="news-dot">📰</span></td>
								<td class="num"><?php echo esc_html( $row['price_band'] ? $row['price_band'] : '—' ); ?></td>
								<td class="num"><?php echo $row['gmp'] !== null ? esc_html( $row['gmp'] ) : '—'; ?></td>
								<td class="num <?php echo ( $row['gmp_percent'] !== null && $row['gmp_percent'] < 0 ) ? 'down' : 'up'; ?>">
									<?php echo $row['gmp_percent'] !== null ? esc_html( $row['gmp_percent'] . '%' ) : '—'; ?>
								</td>
								<td class="num"><?php echo $row['subscription'] !== null ? esc_html( $row['subscription'] . 'x' ) : '—'; ?></td>
								<td><?php echo esc_html( $row['close_date'] ? $row['close_date'] : '—' ); ?></td>
								<td><span class="watch-status status-<?php echo esc_attr( strtolower( $row['status'] ) ); ?>"><?php echo esc_html( ucfirst( $row['status'] ) ); ?></span></td>
							</tr>
						<?php endforeach; ?>
					</tbody>
				</table>
			</div>
			<p class="pulse-note"><?php esc_html_e( 'Grey market premium is unofficial and unregulated sentiment data — it is not a guaranteed indicator of listing price.', 'ipo-bulletin' ); ?></p>
		<?php endif; ?>
	</section>
	<?php
}
