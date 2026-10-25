<?php
/**
 * IPO Bulletin v4 - Standard Archive Template (N28 §13)
 * Unified layout for /news/, IPO guides, category, tag, author, and date archives.
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:24px 0 48px;">
	<header class="archive-header" style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Editorial Archive</span>
		<h1 class="hero-title"><?php the_archive_title(); ?></h1>
		<?php the_archive_description( '<p class="hero-sub" style="margin-top:6px;">', '</p>' ); ?>
	</header>

	<?php if ( have_posts() ) : ?>
	<div class="archive-card-grid ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<?php
		$post_id   = get_the_ID();
		$permalink = get_permalink( $post_id );
		$title     = get_the_title( $post_id );
		$date      = get_the_date( 'j M Y', $post_id );
		$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
		$cat_name  = $cat ? $cat->name : 'IPO Analysis';
		$cat_slug  = $cat ? strtolower( $cat->slug ) : 'ipo-analysis';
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
</div>

<?php get_footer(); ?>
