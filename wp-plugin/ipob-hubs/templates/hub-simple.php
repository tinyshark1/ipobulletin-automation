<?php
/**
 * Stock / index hub (term archive of ipob_stock or ipob_index): latest coverage plus, for a stock that
 * came to market through an IPO we covered, a link back to that IPO hub. Phase 2 extends these pages.
 */

defined( 'ABSPATH' ) || exit;

$is_stock = 'ipob_stock' === $view['term']->taxonomy;
?>
<article class="ipob-hub ipob-hub--<?php echo $is_stock ? 'stock' : 'index'; ?>">
	<nav class="ipob-hub-crumbs" aria-label="Breadcrumb">
		<a href="<?php echo esc_url( home_url( '/' ) ); ?>">Home</a> ›
		<span><?php echo $is_stock ? 'Stocks' : 'Indices'; ?></span> ›
		<span aria-current="page"><?php echo esc_html( $view['name'] ); ?></span>
	</nav>
	<header class="ipob-hub-header">
		<h1><?php echo esc_html( $view['name'] ); ?></h1>
		<?php if ( $is_stock && ( $view['meta']['nse_symbol'] || $view['meta']['bse_code'] ) ) : ?>
			<p class="ipob-hub-badges">
				<?php if ( $view['meta']['nse_symbol'] ) : ?><span class="ipob-badge">NSE: <?php echo esc_html( $view['meta']['nse_symbol'] ); ?></span><?php endif; ?>
				<?php if ( $view['meta']['bse_code'] ) : ?><span class="ipob-badge">BSE: <?php echo esc_html( $view['meta']['bse_code'] ); ?></span><?php endif; ?>
			</p>
		<?php endif; ?>
	</header>

	<?php foreach ( $view['ipo_terms'] as $ipo ) : ?>
		<p class="ipob-hub-stocklink">
			IPO coverage: <a href="<?php echo esc_url( get_term_link( $ipo ) ); ?>"><?php echo esc_html( $ipo->name ); ?> hub →</a>
		</p>
	<?php endforeach; ?>

	<?php ipob_hubs_render_posts( $view['posts'], 'Coverage' ); ?>
</article>
