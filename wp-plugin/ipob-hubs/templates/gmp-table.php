<?php
/**
 * Template: GMP Observations Table
 *
 * Variables passed in:
 *   $rows   - Array of GMP observation rows (up to 10 most recently updated)
 *   $as_of  - Timestamp of data freshness
 */

defined( 'ABSPATH' ) || exit;
?>
<div class="ipob-shortcode-wrap ipob-gmp-table-wrap">
	<div class="ipob-table-responsive" tabindex="0" role="region" aria-label="<?php esc_attr_e( 'Latest GMP Observations Table', 'ipob-hubs' ); ?>">
		<table class="ipob-table ipob-gmp-table">
			<thead>
				<tr>
					<th scope="col"><?php esc_html_e( 'IPO Name', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'Symbol', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'GMP (Rs)', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'GMP (%)', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'Last Updated', 'ipob-hubs' ); ?></th>
				</tr>
			</thead>
			<tbody>
				<?php foreach ( $rows as $row ) :
					$name = (string) ipob_hubs_first( $row, array( 'ipo_name', 'name', 'company_name' ) );
					$slug = (string) ( $row['slug'] ?? '' );
					$term = null;
					if ( $slug && function_exists( 'get_term_by' ) ) {
						$term = get_term_by( 'slug', $slug, 'ipob_ipo' );
						if ( ! $term ) {
							$term = get_term_by( 'slug', preg_replace( '/-ipo$/', '', $slug ), 'ipob_ipo' );
						}
					}

					$symbol = (string) ipob_hubs_first( $row, array( 'nse_symbol', 'symbol', 'ticker' ) );
					$gmp    = ipob_hubs_num( $row['gmp'] ?? null );
					$gmp_pct = ipob_hubs_num( $row['gmp_pct'] ?? null );

					$updated_raw = ipob_hubs_first( $row, array( 'last_updated', 'updated_at', 'timestamp', 'date' ) );
					$row_ts      = ! empty( $updated_raw ) ? strtotime( (string) $updated_raw ) : null;

					$gmp_class = 'ipob-gmp-neutral';
					if ( null !== $gmp ) {
						if ( $gmp > 0 ) {
							$gmp_class = 'ipob-gmp-positive';
						} elseif ( $gmp < 0 ) {
							$gmp_class = 'ipob-gmp-negative';
						}
					}
				?>
					<tr>
						<td class="ipob-col-name">
							<?php if ( $term && function_exists( 'get_term_link' ) && ! is_wp_error( get_term_link( $term ) ) ) : ?>
								<a href="<?php echo esc_url( get_term_link( $term ) ); ?>"><?php echo esc_html( $name ); ?></a>
							<?php else : ?>
								<strong><?php echo esc_html( $name ); ?></strong>
							<?php endif; ?>
						</td>
						<td class="ipob-col-symbol">
							<?php echo esc_html( '' !== $symbol ? $symbol : '—' ); ?>
						</td>
						<td class="ipob-col-gmp <?php echo esc_attr( $gmp_class ); ?>">
							<?php
							if ( null !== $gmp ) {
								$sign = $gmp > 0 ? '+' : ( $gmp < 0 ? '-' : '' );
								$formatted_val = number_format_i18n( abs( $gmp ), floor( $gmp ) == $gmp ? 0 : 2 );
								echo esc_html( $sign . '₹' . $formatted_val );
							} else {
								echo '—';
							}
							?>
						</td>
						<td class="ipob-col-gmp-pct <?php echo esc_attr( $gmp_class ); ?>">
							<?php
							if ( null !== $gmp_pct ) {
								$pct_sign = $gmp_pct > 0 ? '+' : '';
								echo esc_html( $pct_sign . number_format_i18n( $gmp_pct, 2 ) . '%' );
							} else {
								echo '—';
							}
							?>
						</td>
						<td class="ipob-col-updated">
							<?php echo esc_html( $row_ts ? ipob_hubs_ist( $row_ts ) : '—' ); ?>
						</td>
					</tr>
				<?php endforeach; ?>
			</tbody>
		</table>
	</div>
	<div class="ipob-table-meta">
		<p class="ipob-data-timestamp">
			<?php printf( esc_html__( 'Data as of %s', 'ipob-hubs' ), esc_html( ipob_hubs_ist( $as_of ) ) ); ?>
		</p>
		<p class="ipob-disclaimer">
			<?php esc_html_e( 'Grey market premium (GMP) is indicative and for educational purposes only.', 'ipob-hubs' ); ?>
		</p>
	</div>
</div>
