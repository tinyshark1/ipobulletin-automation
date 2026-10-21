<?php
/**
 * Template Name: Cryptocurrencies
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$crypto = function_exists( 'ipob_get_all_crypto_quotes' ) ? ipob_get_all_crypto_quotes() : array();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Digital Assets Tape</span>
		<h1 class="hero-title">Cryptocurrency Prices &amp; Market Capitalization</h1>
		<p class="hero-sub">Live 24-hour prices and percentage moves for Bitcoin, Ethereum, and leading digital tokens.</p>
	</header>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table">
			<thead>
				<tr>
					<th>Asset</th>
					<th>Symbol</th>
					<th>Price (USD)</th>
					<th>24h Change %</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $crypto ) ) : ?>
					<?php foreach ( $crypto as $q ) : ?>
						<?php
						$val   = $q['price'] ?? '—';
						$pct   = $q['change_pct'] ?? 0.0;
						$is_up = floatval( $pct ) >= 0;
						$color_style = $is_up ? 'color:var(--color-gain);' : 'color:var(--color-loss);';
						?>
						<tr>
							<td><strong><?php echo esc_html( $q['name'] ?? 'Crypto' ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( strtoupper( $q['symbol'] ?? '' ) ); ?></span></td>
							<td class="tnum" style="font-weight:600;">$<?php echo is_numeric( $val ) ? number_format( (float)$val, 2 ) : esc_html( $val ); ?></td>
							<td class="tnum" style="<?php echo esc_attr( $color_style ); ?> font-weight:700;">
								<?php echo is_numeric( $pct ) ? ( ( $is_up ? '+' : '' ) . number_format( (float)$pct, 2 ) . '%' ) : esc_html( $pct ); ?>
							</td>
						</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="4" style="text-align:center; padding:24px; color:var(--text-muted);">
							Cryptocurrency feed currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
</div>

<?php get_footer(); ?>
