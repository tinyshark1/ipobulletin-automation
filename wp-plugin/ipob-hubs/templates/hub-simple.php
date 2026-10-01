<?php
/**
 * Stock / index hub (term archive of ipob_stock or ipob_index): latest coverage; a stock hub adds its sector,
 * the indices it belongs to and a link back to the IPO hub when it came to market through an IPO we covered;
 * an index hub adds its constituents (official list, with the date and source) linked to stock hubs.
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
		<?php if ( $is_stock && ( $view['meta']['nse_symbol'] || $view['meta']['bse_code'] || $view['sector'] ) ) : ?>
			<p class="ipob-hub-badges">
				<?php if ( $view['meta']['nse_symbol'] ) : ?><span class="ipob-badge">NSE: <?php echo esc_html( $view['meta']['nse_symbol'] ); ?></span><?php endif; ?>
				<?php if ( $view['meta']['bse_code'] ) : ?><span class="ipob-badge">BSE: <?php echo esc_html( $view['meta']['bse_code'] ); ?></span><?php endif; ?>
				<?php if ( $view['sector'] ) : ?><span class="ipob-badge"><?php echo esc_html( $view['sector'] ); ?></span><?php endif; ?>
			</p>
		<?php endif; ?>
		<?php if ( $view['indices'] ) : ?>
			<p class="ipob-hub-indices">Part of:
				<?php
				$links = array();
				foreach ( $view['indices'] as $idx ) {
					$links[] = '<a href="' . esc_url( get_term_link( $idx ) ) . '">' . esc_html( $idx->name ) . '</a>';
				}
				echo implode( ', ', $links ); // phpcs:ignore WordPress.Security.EscapeOutput -- escaped above
				?>
			</p>
		<?php endif; ?>
	</header>

	<?php foreach ( $view['ipo_terms'] as $ipo ) : ?>
		<p class="ipob-hub-stocklink">
			IPO coverage: <a href="<?php echo esc_url( get_term_link( $ipo ) ); ?>"><?php echo esc_html( $ipo->name ); ?> hub →</a>
		</p>
	<?php endforeach; ?>

	<?php ipob_hubs_render_posts( $view['posts'], 'Coverage' ); ?>

	<?php if ( $view['constituents'] ) : ?>
		<section class="ipob-hub-block ipob-hub-constituents" aria-labelledby="ipob-const-h">
			<h2 id="ipob-const-h"><?php echo esc_html( $view['name'] ); ?> constituents (<?php echo count( $view['constituents'] ); ?>)</h2>
			<ul class="ipob-const-list">
				<?php foreach ( $view['constituents'] as $c ) : ?>
					<li>
						<?php if ( $c['url'] ) : ?>
							<a href="<?php echo esc_url( $c['url'] ); ?>" data-ipob-term="<?php echo esc_attr( 'stock:' . sanitize_title( $c['symbol'] ) ); ?>"><?php echo esc_html( $c['name'] ); ?></a>
						<?php else : ?>
							<span><?php echo esc_html( $c['name'] ); ?></span>
						<?php endif; ?>
						<span class="ipob-const-meta"><?php echo esc_html( $c['symbol'] . ( $c['sector'] ? ' · ' . $c['sector'] : '' ) ); ?></span>
					</li>
				<?php endforeach; ?>
			</ul>
			<?php if ( $view['const_as_of'] ) : ?>
				<p class="ipob-hub-asof">List as of <?php echo esc_html( wp_date( 'j M Y', strtotime( $view['const_as_of'] . ' 12:00:00' ) ) ); ?>
					<?php if ( $view['const_source'] ) : ?> · Source: <a href="<?php echo esc_url( $view['const_source'] ); ?>" rel="nofollow noopener">NSE Indices</a><?php endif; ?>
				</p>
			<?php endif; ?>
		</section>
	<?php endif; ?>
</article>
