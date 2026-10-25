<?php
/**
 * IPO Bulletin v4 - Standard Archive Grid & Pagination (N28 §13)
 */
if ( ! defined( 'ABSPATH' ) ) exit;
?>
<?php if ( have_posts() ) : ?>
	<div class="archive-card-grid ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
			<?php get_template_part( 'template-parts/archive-card' ); ?>
		<?php endwhile; ?>
	</div>

	<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Posts pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
		<?php
		echo paginate_links( array(
			'prev_text' => __( '← Previous', 'ipobulletin' ),
			'next_text' => __( 'Next →', 'ipobulletin' ),
			'type'      => 'list',
			'mid_size'  => 2,
		) );
		?>
	</nav>
<?php else : ?>
	<div class="empty-state-box">
		<p><?php esc_html_e( 'No articles found in this archive.', 'ipobulletin' ); ?></p>
	</div>
<?php endif; ?>
