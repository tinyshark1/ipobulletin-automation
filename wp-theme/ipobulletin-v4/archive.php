<?php
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:24px 0;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Editorial Archive</span>
		<h1 class="hero-title"><?php the_archive_title(); ?></h1>
		<?php the_archive_description( '<p class="hero-sub">', '</p>' ); ?>
	</header>

	<?php if ( have_posts() ) : ?>
	<div class="ipo-card-grid">
		<?php while ( have_posts() ) : the_post(); ?>
		<article class="ipo-card">
			<?php
			$card_thumb = function_exists( 'ipob_get_safe_post_thumbnail_html' )
				? ipob_get_safe_post_thumbnail_html( get_the_ID(), 'medium_large', 'post-card-thumb' )
				: ( has_post_thumbnail() ? get_the_post_thumbnail( get_the_ID(), 'medium_large', array( 'class' => 'post-card-thumb', 'loading' => 'lazy', 'alt' => esc_attr( get_the_title() ) ) ) : '' );
			if ( ! empty( $card_thumb ) ) : ?>
				<a href="<?php the_permalink(); ?>" style="display:block; margin-bottom:12px; border-radius:8px; overflow:hidden;">
					<?php echo $card_thumb; ?>
				</a>
			<?php endif; ?>
			<div>
				<?php echo ipob_primary_category_badge( get_the_ID(), 'badge-teal', 'IPO Analysis' ); ?>
				<span class="post-meta-date"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
				<h3 class="ipo-name" style="font-size:16px;">
					<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
				</h3>
				<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
					<?php echo esc_html( wp_trim_words( get_the_excerpt(), 20 ) ); ?>
				</p>
			</div>
			<div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">
				Read Article →
			</div>
		</article>
		<?php endwhile; ?>
	</div>
	<div style="margin-top:32px;">
		<?php the_posts_pagination(); ?>
	</div>
	<?php else : ?>
	<div class="empty-state-box">
		<p>No articles found in this category.</p>
	</div>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
