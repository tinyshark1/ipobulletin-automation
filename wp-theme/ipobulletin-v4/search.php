<?php
/**
 * IPO Bulletin v4 - Search Results Template
 *
 * Handles both non-empty and empty search queries cleanly.
 * Displays result count, 10 results per page, cards with title, date pill, 25-word excerpt.
 * Empty query displays a clean prompt: "Type a company or IPO name" with search box.
 */

if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$raw_query    = get_search_query( false );
$search_query = trim( $raw_query );
$has_query    = ( '' !== $search_query );
global $wp_query;
$total_results = $has_query ? (int) $wp_query->found_posts : 0;
?>

<div class="container" style="padding:24px 0 48px;">
	<header style="margin-bottom:24px;">
		<span class="badge-teal" style="margin-bottom:8px;">Search IPO Bulletin</span>
		<?php if ( $has_query ) : ?>
			<h1 class="hero-title" style="margin-bottom:8px;">
				Search results for &ldquo;<?php echo esc_html( $search_query ); ?>&rdquo;
			</h1>
			<p class="hero-sub" style="margin-bottom:16px;">
				<?php
				printf(
					esc_html( _n( 'Found %d result for your query.', 'Found %d results for your query.', $total_results, 'ipobulletin' ) ),
					$total_results
				);
				?>
			</p>
		<?php else : ?>
			<h1 class="hero-title" style="margin-bottom:8px;">
				Type a company or IPO name
			</h1>
			<p class="hero-sub" style="margin-bottom:16px;">
				Search across all IPO filings, allotment updates, grey market figures, and investor guides.
			</p>
		<?php endif; ?>

		<!-- Search Bar Form -->
		<form role="search" method="get" class="search-form" action="<?php echo esc_url( home_url( '/' ) ); ?>" style="max-width:560px; display:flex; gap:8px; margin:16px 0 28px;">
			<input type="search" class="search-field" placeholder="Search IPOs, companies, guides..." value="<?php echo esc_attr( $search_query ); ?>" name="s" required style="flex:1; padding:10px 14px; border:1px solid var(--border-color); border-radius:var(--radius-sm); font-size:14px; background:var(--bg-surface); color:var(--text-main);" />
			<button type="submit" class="btn-auth-header" style="background:var(--brand-accent); color:#ffffff; border:none; padding:0 20px; font-weight:600; border-radius:var(--radius-sm); cursor:pointer;">Search</button>
		</form>
	</header>

	<?php if ( ! $has_query ) : ?>
		<!-- Empty query prompt state -->
		<div class="empty-search-state" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:28px 20px; max-width:680px;">
			<h3 style="font-size:16px; font-weight:700; color:var(--text-main); margin-bottom:10px;">Popular IPO Topics</h3>
			<p style="font-size:14px; color:var(--text-muted); margin-bottom:16px; line-height:1.5;">Looking for live market data, allotment status, or upcoming issues? Explore these quick links:</p>
			<div style="display:flex; flex-wrap:wrap; gap:8px;">
				<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip">Upcoming IPOs</a>
				<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="sub-nav-chip">Open Issues</a>
				<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" class="sub-nav-chip">GMP Updates</a>
				<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>" class="sub-nav-chip">Check Allotment</a>
				<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>" class="sub-nav-chip">Recently Listed</a>
			</div>
		</div>

	<?php elseif ( have_posts() ) : ?>
		<div class="archive-card-grid ipo-card-grid">
			<?php while ( have_posts() ) : the_post(); ?>
			<?php
			$post_id   = get_the_ID();
			$permalink = get_permalink( $post_id );
			$title     = get_the_title( $post_id );
			$date      = get_the_date( 'j M Y', $post_id );
			$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
			$cat_name  = $cat ? $cat->name : 'IPO Analysis';
			$cat_slug  = $cat ? strtolower( $cat->slug ) : 'market-analysis';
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

		<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Search results pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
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
		<!-- No matching results state -->
		<div class="empty-state-box" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:32px 20px; text-align:center; max-width:680px;">
			<h3 style="font-size:16px; font-weight:700; color:var(--text-main); margin-bottom:8px;">No matching articles found</h3>
			<p style="font-size:14px; color:var(--text-muted); margin-bottom:20px; line-height:1.5;">We couldn't find any results matching &ldquo;<?php echo esc_html( $search_query ); ?>&rdquo;. Please check the spelling or search with a different keyword.</p>
			<div style="display:flex; justify-content:center; gap:10px; flex-wrap:wrap;">
				<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip">View Upcoming IPOs</a>
				<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" class="sub-nav-chip">Check Live GMP</a>
				<a href="<?php echo esc_url( home_url( '/' ) ); ?>" class="sub-nav-chip">Return to Homepage</a>
			</div>
		</div>
	<?php endif; ?>
</div>

<?php get_footer(); ?>
