<?php
/**
 * Template Name: Reader Profile Page
 * Template for /reader-profile/ handling account management & DPDP data rights.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

get_header();
?>

<div class="container" style="padding-top:24px; padding-bottom:48px;">
	<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); ?>
		<?php if ( function_exists( 'ipob_accounts_render_profile_shortcode' ) ) : ?>
			<?php echo do_shortcode( '[ipob_reader_profile]' ); ?>
		<?php else : ?>
			<div class="article-body">
				<?php the_content(); ?>
			</div>
		<?php endif; ?>
	<?php endwhile; endif; ?>
</div>

<?php get_footer(); ?>
