<?php
/**
 * IPO hub (term archive of ipob_ipo). Expects $view from ipob_hubs_current_view().
 * Data blocks appear only when complete; wording is factual (no buy/apply/avoid, no ratings).
 */

defined( 'ABSPATH' ) || exit;

$b = $view['blocks'];
?>
<article class="ipob-hub ipob-hub--ipo">
	<nav class="ipob-hub-crumbs" aria-label="Breadcrumb">
		<a href="<?php echo esc_url( home_url( '/' ) ); ?>">Home</a> ›
		<a href="<?php echo esc_url( home_url( '/ipo/' ) ); ?>">IPOs</a> ›
		<span aria-current="page"><?php echo esc_html( $view['name'] ); ?></span>
	</nav>

	<header class="ipob-hub-header">
		<h1><?php echo esc_html( $view['name'] ); ?></h1>
		<p class="ipob-hub-badges">
			<?php if ( $view['board'] ) : ?>
				<span class="ipob-badge ipob-badge--board"><?php echo 'sme' === $view['board'] ? 'SME' : 'Mainboard'; ?></span>
			<?php endif; ?>
			<?php if ( $view['status'] ) : ?>
				<span class="ipob-badge ipob-badge--status ipob-status-<?php echo esc_attr( $view['status'] ); ?>"><?php echo esc_html( ipob_hubs_status_label( $view['status'] ) ); ?></span>
			<?php endif; ?>
		</p>
		<?php if ( $view['intro'] ) : ?>
			<p class="ipob-hub-intro"><?php echo esc_html( $view['intro'] ); ?></p>
		<?php endif; ?>
		<?php if ( $view['dates'] ) : ?>
			<ol class="ipob-hub-dates" aria-label="Key dates">
				<?php foreach ( IPOB_HUBS_DATE_KEYS as $k ) : ?>
					<?php if ( ! empty( $view['dates'][ $k ] ) ) : ?>
						<li class="<?php echo $view['dates'][ $k ] <= ipob_hubs_today() ? 'is-past' : 'is-future'; ?>">
							<span class="ipob-hub-date-label"><?php echo esc_html( ipob_hubs_date_label( $k ) ); ?></span>
							<time datetime="<?php echo esc_attr( $view['dates'][ $k ] ); ?>"><?php echo esc_html( wp_date( 'j M Y', strtotime( $view['dates'][ $k ] ) ) ); ?></time>
						</li>
					<?php endif; ?>
				<?php endforeach; ?>
			</ol>
		<?php endif; ?>
	</header>

	<?php if ( $view['latest'] ) : ?>
		<section class="ipob-hub-latest" aria-labelledby="ipob-hub-latest-h">
			<h2 id="ipob-hub-latest-h">Latest on <?php echo esc_html( $view['name'] ); ?></h2>
			<ul>
				<?php foreach ( $view['latest'] as $p ) : ?>
					<li><a href="<?php echo esc_url( get_permalink( $p ) ); ?>"><?php echo esc_html( get_the_title( $p ) ); ?></a> <span class="ipob-hub-latest-date"><?php echo esc_html( get_the_date( 'j M Y', $p ) ); ?></span></li>
				<?php endforeach; ?>
			</ul>
		</section>
	<?php endif; ?>

	<?php
	/** "Follow this IPO" form (ipob-mail 1.3.0+). */
	do_action( 'ipob_hubs_ipo_follow', $view['term'], $view );
	?>

	<?php if ( $view['stock_term'] ) : ?>
		<p class="ipob-hub-stocklink">
			<?php echo esc_html( preg_replace( '/\s+IPO$/i', '', $view['name'] ) ); ?> is now listed.
			<a href="<?php echo esc_url( get_term_link( $view['stock_term'] ) ); ?>">Follow the stock: <?php echo esc_html( $view['stock_term']->name ); ?> →</a>
		</p>
	<?php endif; ?>

	<?php if ( isset( $b['price'] ) ) : ?>
		<section class="ipob-hub-block" aria-labelledby="ipob-b-price">
			<h2 id="ipob-b-price">Issue details</h2>
			<dl class="ipob-hub-facts">
				<dt>Price band</dt><dd><?php echo ipob_hubs_fmt_inr( $b['price']['price_low'] ); ?>–<?php echo ipob_hubs_fmt_inr( $b['price']['price_high'] ); ?> per share</dd>
				<dt>Lot size</dt><dd><?php echo esc_html( number_format_i18n( $b['price']['lot_size'] ) ); ?> shares</dd>
			</dl>
			<?php echo ipob_hubs_data_note( $b['price'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
		</section>
	<?php endif; ?>

	<?php if ( isset( $b['gmp'] ) ) : ?>
		<section class="ipob-hub-block" aria-labelledby="ipob-b-gmp">
			<h2 id="ipob-b-gmp">Grey market premium (unofficial)</h2>
			<p class="ipob-hub-note">GMP is an unofficial, unregulated grey-market indicator. It is not published or verified by SEBI, NSE or BSE and does not predict listing performance.</p>
			<table class="ipob-hub-table">
				<thead><tr><th scope="col">Date</th><th scope="col">GMP (unofficial)</th></tr></thead>
				<tbody>
				<?php foreach ( $b['gmp']['rows'] as $r ) : ?>
					<tr><td><?php echo esc_html( wp_date( 'j M Y', strtotime( $r['date'] ) ) ); ?></td><td><?php echo ipob_hubs_fmt_inr( $r['gmp'] ); ?></td></tr>
				<?php endforeach; ?>
				</tbody>
			</table>
			<?php echo ipob_hubs_data_note( $b['gmp'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
		</section>
	<?php endif; ?>

	<?php if ( isset( $b['subscription'] ) ) : ?>
		<section class="ipob-hub-block" aria-labelledby="ipob-b-sub">
			<h2 id="ipob-b-sub">Subscription by day</h2>
			<table class="ipob-hub-table">
				<thead><tr><th scope="col">Day</th><th scope="col">QIB</th><th scope="col">NII</th><th scope="col">Retail</th><th scope="col">Total</th></tr></thead>
				<tbody>
				<?php foreach ( $b['subscription']['rows'] as $r ) : ?>
					<tr>
						<td><?php echo esc_html( is_numeric( $r['day'] ) ? 'Day ' . (int) $r['day'] : (string) $r['day'] ); ?></td>
						<td><?php echo ipob_hubs_fmt_x( $r['qib'] ); ?></td>
						<td><?php echo ipob_hubs_fmt_x( $r['nii'] ); ?></td>
						<td><?php echo ipob_hubs_fmt_x( $r['retail'] ); ?></td>
						<td><?php echo ipob_hubs_fmt_x( $r['total'] ); ?></td>
					</tr>
				<?php endforeach; ?>
				</tbody>
			</table>
			<?php echo ipob_hubs_data_note( $b['subscription'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
		</section>
	<?php endif; ?>

	<?php if ( isset( $b['listing'] ) ) : ?>
		<section class="ipob-hub-block" aria-labelledby="ipob-b-listing">
			<h2 id="ipob-b-listing">Allotment and listing</h2>
			<dl class="ipob-hub-facts">
				<dt>Issue price</dt><dd><?php echo ipob_hubs_fmt_inr( $b['listing']['issue_price'] ); ?></dd>
				<dt>Listing price</dt><dd><?php echo ipob_hubs_fmt_inr( $b['listing']['listing_price'] ); ?> on <?php echo esc_html( wp_date( 'j M Y', strtotime( $b['listing']['listing_date'] ) ) ); ?></dd>
				<dt>Change vs issue price</dt><dd><?php echo esc_html( sprintf( '%+.1f%%', $b['listing']['gain_pct'] ) ); ?></dd>
				<?php if ( $b['listing']['allotment'] ) : ?>
					<dt>Retail allotment ratio</dt><dd><?php echo esc_html( $b['listing']['allotment'] ); ?></dd>
				<?php endif; ?>
			</dl>
			<?php echo ipob_hubs_data_note( $b['listing'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
		</section>
	<?php endif; ?>

	<?php ipob_hubs_render_posts( $view['posts'] ); ?>
</article>
