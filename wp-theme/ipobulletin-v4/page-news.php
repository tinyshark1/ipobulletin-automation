<?php
/**
 * Template Name: News Archive
 * IPO Bulletin v4 - News Archive Page (N28 §13)
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$paged = get_query_var( 'paged' ) ? (int) get_query_var( 'paged' ) : ( get_query_var( 'page' ) ? (int) get_query_var( 'page' ) : 1 );
$news_query = new WP_Query( array(
	'post_type'      => 'post',
	'post_status'    => 'publish',
	'posts_per_page' => 12,
	'paged'          => $paged,
) );
?>
<div class="container" style="padding:24px 0 48px;">
	<header class="archive-header" style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Market Intelligence</span>
		<h1 class="hero-title">IPO News &amp; Market Analysis</h1>
		<p class="hero-sub" style="margin-top:6px;">Latest news, grey market movement, regulatory filings, and deep-dive IPO research.</p>
	</header>

	<?php if ( $news_query->have_posts() ) : ?>
	<div class="archive-card-grid ipo-card-grid">
		<?php while ( $news_query->have_posts() ) : $news_query->the_post(); ?>
			<?php get_template_part( 'template-parts/archive-card' ); ?>
		<?php endwhile; wp_reset_postdata(); ?>
	</div>

	<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Posts pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
		<?php
		echo paginate_links( array(
			'total'     => $news_query->max_num_pages,
			'current'   => $paged,
			'prev_text' => __( '← Previous', 'ipobulletin' ),
			'next_text' => __( 'Next →', 'ipobulletin' ),
			'type'      => 'list',
			'mid_size'  => 2,
		) );
		?>
	</nav>
	<?php else : ?>
	<div class="empty-state-box">
		<p><?php esc_html_e( 'No news articles found.', 'ipobulletin' ); ?></p>
	</div>
	<?php endif; ?>
</div>
<?php get_footer(); ?>
