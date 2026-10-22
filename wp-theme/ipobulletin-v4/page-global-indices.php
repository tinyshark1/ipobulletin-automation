<?php
/**
 * Template Name: Global Indices
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$indices = function_exists( 'ipob_get_all_global_indices' ) ? ipob_get_all_global_indices() : array();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Worldwide Equity Markets</span>
		<h1 class="hero-title">Global Stock Market Indices: Dow, Nasdaq, S&amp;P 500, FTSE &amp; Asian Markets</h1>
		<p class="hero-sub">How major world market benchmark indices are trading across Asia, Europe, and the Americas.</p>
	</header>

	<div class="ipob-table-wrapper">
		<div class="table-scroll-hint"><span class="swipe-icon">👉</span> Scroll / swipe table horizontally to view all columns</div>
		<table class="ipob-table">
			<thead>
				<tr>
					<th>Market / Index</th>
					<th>Country / Region</th>
					<th>Current Value</th>
					<th>Change %</th>
				</tr>
			</thead>
			<tbody>
				<?php if ( ! empty( $indices ) ) : ?>
					<?php foreach ( $indices as $q ) : ?>
						<?php
						$val   = $q['price'] ?? '—';
						$pct   = $q['change_pct'] ?? 0.0;
						$is_up = floatval( $pct ) >= 0;
						$color_style = $is_up ? 'color:var(--color-gain);' : 'color:var(--color-loss);';
						?>
						<tr>
							<td><strong><?php echo esc_html( $q['name'] ?? 'Index' ); ?></strong></td>
							<td><span class="badge-board"><?php echo esc_html( $q['region'] ?? 'Global' ); ?></span></td>
							<td class="tnum" style="font-weight:600;"><?php echo is_numeric( $val ) ? number_format( (float)$val, 2 ) : esc_html( $val ); ?></td>
							<td class="tnum" style="<?php echo esc_attr( $color_style ); ?> font-weight:700;">
								<?php echo is_numeric( $pct ) ? ( ( $is_up ? '+' : '' ) . number_format( (float)$pct, 2 ) . '%' ) : esc_html( $pct ); ?>
							</td>
						</tr>
					<?php endforeach; ?>
				<?php else : ?>
					<tr>
						<td colspan="4" style="text-align:center; padding:24px; color:var(--text-muted);">
							Global market indices feed currently updating. Check back shortly.
						</td>
					</tr>
				<?php endif; ?>
			</tbody>
		</table>
	</div>
</div>

<?php get_footer(); ?>
