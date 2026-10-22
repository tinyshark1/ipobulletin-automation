<?php
/**
 * Template Name: Market Data
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Dalal Street Tape</span>
		<h1 class="hero-title">Live Indian Stock Market Movers &amp; Market Data</h1>
		<p class="hero-sub">Full Market Movers board (gainers, losers, most active) and Stock Action tracker across NSE and BSE.</p>
	</header>

	<main id="main-content" role="main">
		<?php
		if ( function_exists( 'ipob_render_market_movers' ) ) ipob_render_market_movers();
		if ( function_exists( 'ipob_render_stock_action_section' ) ) ipob_render_stock_action_section();
		?>
	</main>
</div>

<?php get_footer(); ?>
