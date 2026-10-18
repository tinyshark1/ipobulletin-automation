<?php if ( ! defined( 'ABSPATH' ) ) exit; get_header(); ?>
<div class="container" style="padding:24px 0;">
<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); the_title('<h2>', '</h2>'); the_content(); endwhile; endif; ?>
</div>
<?php get_footer(); ?>