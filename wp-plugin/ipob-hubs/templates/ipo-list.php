<?php
/**
 * Template: Upcoming & Open IPO List Table
 *
 * Variables passed in:
 *   $rows   - Array of filtered IPO rows
 *   $as_of  - Timestamp of data freshness
 */

defined( 'ABSPATH' ) || exit;
?>
<div class="ipob-shortcode-wrap ipob-ipo-list-wrap">
	<div class="ipob-table-responsive" tabindex="0" role="region" aria-label="<?php esc_attr_e( 'IPOs List Table', 'ipob-hubs' ); ?>">
		<table class="ipob-table ipob-ipo-list-table">
			<thead>
				<tr>
					<th scope="col"><?php esc_html_e( 'Company Name', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'Symbol', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'ISIN', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'Status', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'Price Band', 'ipob-hubs' ); ?></th>
					<th scope="col"><?php esc_html_e( 'Issue Size', 'ipob-hubs' ); ?></th>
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

					// Symbol: check row, then term meta if available
					$symbol = (string) ipob_hubs_first( $row, array( 'nse_symbol', 'symbol', 'ticker', 'bse_symbol' ) );
					if ( '' === $symbol && $term && function_exists( 'get_term_meta' ) ) {
						$meta_sym = (string) get_term_meta( is_object( $term ) ? $term->term_id : $term, 'nse_symbol', true );
						if ( '' !== $meta_sym ) {
							$symbol = $meta_sym;
						}
					}

					// ISIN: check row, then term meta if available
					$isin = (string) ipob_hubs_first( $row, array( 'isin', 'ISIN' ) );
					if ( '' === $isin && $term && function_exists( 'get_term_meta' ) ) {
						$meta_isin = (string) get_term_meta( is_object( $term ) ? $term->term_id : $term, 'isin', true );
						if ( '' !== $meta_isin ) {
							$isin = $meta_isin;
						}
					}

					// Status
					$status_raw = strtolower( trim( (string) ( $row['status'] ?? '' ) ) );
					if ( in_array( $status_raw, array( 'bidding', 'open', 'live' ), true ) ) {
						$status_slug  = 'open';
						$status_label = __( 'Open', 'ipob-hubs' );
					} elseif ( 'upcoming' === $status_raw ) {
						$status_slug  = 'upcoming';
						$status_label = __( 'Upcoming', 'ipob-hubs' );
					} elseif ( 'closed' === $status_raw ) {
						$status_slug  = 'closed';
						$status_label = __( 'Closed', 'ipob-hubs' );
					} elseif ( 'listed' === $status_raw ) {
						$status_slug  = 'listed';
						$status_label = __( 'Listed', 'ipob-hubs' );
					} else {
						$status_slug  = $status_raw ? $status_raw : 'unknown';
						$status_label = ucfirst( $status_raw );
					}

					// Price Band
					$low  = ipob_hubs_num( $row['price_band_low'] ?? null );
					$high = ipob_hubs_num( $row['price_band_high'] ?? null );
					$price_band_str = '—';
					if ( null !== $low && null !== $high ) {
						if ( $low === $high || $high <= 0 ) {
							$price_band_str = '₹' . number_format_i18n( $low, floor( $low ) == $low ? 0 : 2 );
						} else {
							$price_band_str = '₹' . number_format_i18n( $low, floor( $low ) == $low ? 0 : 2 ) . ' – ₹' . number_format_i18n( $high, floor( $high ) == $high ? 0 : 2 );
						}
					} elseif ( null !== $high && $high > 0 ) {
						$price_band_str = '₹' . number_format_i18n( $high, floor( $high ) == $high ? 0 : 2 );
					} elseif ( null !== $low && $low > 0 ) {
						$price_band_str = '₹' . number_format_i18n( $low, floor( $low ) == $low ? 0 : 2 );
					}

					// Issue Size
					$issue_size_raw = ipob_hubs_first( $row, array( 'issue_size_cr', 'issue_size', 'size_cr' ) );
					$size_num       = ipob_hubs_num( $issue_size_raw );
					$size_str       = '—';
					if ( null !== $size_num && $size_num > 0 ) {
						$size_str = '₹' . number_format_i18n( $size_num, floor( $size_num ) == $size_num ? 0 : 2 ) . ' Cr';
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
						<td class="ipob-col-isin">
							<?php echo esc_html( '' !== $isin ? $isin : '—' ); ?>
						</td>
						<td class="ipob-col-status">
							<span class="ipob-status-badge ipob-status-<?php echo esc_attr( $status_slug ); ?>">
								<?php echo esc_html( $status_label ); ?>
							</span>
						</td>
						<td class="ipob-col-price">
							<?php echo esc_html( $price_band_str ); ?>
						</td>
						<td class="ipob-col-size">
							<?php echo esc_html( $size_str ); ?>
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
	</div>
</div>
