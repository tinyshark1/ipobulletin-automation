<?php
/**
 * IPO Bulletin v4 - Standard Archive Post Card (N28 §13)
 * Used uniformly across: /news/, IPO guides, category, tag, author, search, and home Latest feed.
 */
if ( ! defined( 'ABSPATH' ) ) exit;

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
		<?php
		if ( function_exists( 'ipob_category_media_tile' ) ) {
			echo ipob_category_media_tile( $post_id, $cat_name, $cat_slug );
		} elseif ( function_exists( 'ipob_card_media' ) ) {
			echo ipob_card_media( $post_id, 'medium' );
		}
		?>
	</a>
	<div class="archive-card-body research-card-body">
		<div class="archive-card-meta research-card-meta">
			<?php
		if ( function_exists( 'ipob_primary_category_badge' ) ) {
			echo ipob_primary_category_badge( $post_id, 'badge-teal', $cat_name );
		}
		?>
			<span class="archive-card-date research-card-date"><?php echo esc_html( $date ); ?></span>
		</div>
		<h3 class="archive-card-title research-card-title ipo-name">
			<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
		</h3>
	</div>
</article>
