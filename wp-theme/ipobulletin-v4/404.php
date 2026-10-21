<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:60px 16px; text-align:center;">
	<div style="max-width:540px; margin:0 auto;">
		<div style="font-size:64px; font-weight:800; color:var(--brand-accent); font-family:var(--font-headline); margin-bottom:12px;">404</div>
		<h1 class="hero-title" style="margin-bottom:12px;">Page Not Found</h1>
		<p class="hero-sub" style="margin:0 auto 24px;">
			The page or filing report you requested does not exist or has moved. Explore our core primary market hubs below:
		</p>

		<div style="display:flex; flex-wrap:wrap; gap:12px; justify-content:center; margin-bottom:32px;">
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="btn-signup" style="display:inline-block;">Upcoming IPOs <?php echo gmdate('Y'); ?></a>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="sub-nav-chip active" style="font-size:14px;">Open for Bidding</a>
			<a href="<?php echo esc_url( home_url( '/' ) ); ?>" class="sub-nav-chip" style="font-size:14px;">Back to Homepage</a>
		</div>
	</div>
</div>

<?php get_footer(); ?>
