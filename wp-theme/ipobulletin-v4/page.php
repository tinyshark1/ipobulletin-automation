<?php if ( ! defined( 'ABSPATH' ) ) exit; get_header(); ?>
<div class="container" style="padding:24px 0; max-width:840px;">
	<?php while ( have_posts() ) : the_post(); ?>
		<article id="page-<?php the_ID(); ?>" <?php post_class(); ?>>
			<h1 class="hero-title" style="margin-bottom:16px;"><?php the_title(); ?></h1>
			<div class="article-body">
				<?php the_content(); ?>
			</div>
		</article>
	<?php endwhile; ?>
</div>
<?php get_footer(); ?>