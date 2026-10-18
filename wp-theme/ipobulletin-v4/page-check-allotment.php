<?php
/**
 * Template Name: Check Allotment Status
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Official Allotment Portals</span>
		<h1 class="hero-title">Check IPO Allotment Status Online</h1>
		<p class="hero-sub">Direct, verified access to official registrar portals and exchange query engines for all Mainboard &amp; SME IPOs.</p>
	</header>

	<main id="main-content" role="main">
		<?php if ( function_exists( 'ipob_render_allotment_status_section' ) ) ipob_render_allotment_status_section(); ?>
	</main>
</div>

<?php get_footer(); ?>
