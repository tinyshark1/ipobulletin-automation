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
			<?php
			$post_id   = get_the_ID();
			$permalink = get_permalink( $post_id );
			$title     = get_the_title( $post_id );
			$date      = get_the_date( 'j M Y', $post_id );
			$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
			$cat_name  = $cat ? $cat->name : 'IPO News';
			$cat_slug  = $cat ? strtolower( $cat->slug ) : 'ipo-news';
			?>
			<article class="archive-card ipo-card research-card" data-post-id="<?php echo esc_attr( $post_id ); ?>">
				<a href="<?php echo esc_url( $permalink ); ?>" class="archive-card-media research-card-media" tabindex="-1" aria-hidden="true">
					<?php echo function_exists( 'ipob_category_media_tile' ) ? ipob_category_media_tile( $post_id, $cat_name, $cat_slug ) : ( function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id ) : '' ); ?>
				</a>
				<div class="archive-card-body research-card-body">
					<div class="archive-card-meta research-card-meta">
						<?php echo ipob_primary_category_badge( $post_id, 'badge-teal', $cat_name ); ?>
						<span class="archive-card-date research-card-date"><?php echo esc_html( $date ); ?></span>
					</div>
				<h3 class="archive-card-title research-card-title ipo-name">
					<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
				</h3>
			</div>
		</article>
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
