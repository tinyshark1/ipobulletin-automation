"""Apply Part 13: Standard archive layout for News, guides, categories, tags, author, search."""
import os

def apply_part13():
    theme_dir = "wp-theme/ipobulletin-v4"
    parts_dir = os.path.join(theme_dir, "template-parts")
    os.makedirs(parts_dir, exist_ok=True)

    # 1. template-parts/archive-card.php
    card_php = """<?php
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
\t<a href="<?php echo esc_url( $permalink ); ?>" class="archive-card-media research-card-media" tabindex="-1" aria-hidden="true">
\t\t<?php
\t\tif ( function_exists( 'ipob_category_media_tile' ) ) {
\t\t\techo ipob_category_media_tile( $post_id, $cat_name, $cat_slug );
\t\t} elseif ( function_exists( 'ipob_card_media' ) ) {
\t\t\techo ipob_card_media( $post_id, 'medium' );
\t\t}
\t\t?>
\t</a>
\t<div class="archive-card-body research-card-body">
\t\t<div class="archive-card-meta research-card-meta">
\t\t\t<?php
\t\tif ( function_exists( 'ipob_primary_category_badge' ) ) {
\t\t\techo ipob_primary_category_badge( $post_id, 'badge-teal', $cat_name );
\t\t}
\t\t?>
\t\t\t<span class="archive-card-date research-card-date"><?php echo esc_html( $date ); ?></span>
\t\t</div>
\t\t<h3 class="archive-card-title research-card-title ipo-name">
\t\t\t<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
\t\t</h3>
\t</div>
</article>
"""
    with open(os.path.join(parts_dir, "archive-card.php"), "w", encoding="utf-8") as f:
        f.write(card_php)
    print("Created template-parts/archive-card.php")

    # 2. template-parts/archive-grid.php
    grid_php = """<?php
/**
 * IPO Bulletin v4 - Standard Archive Grid & Pagination (N28 §13)
 */
if ( ! defined( 'ABSPATH' ) ) exit;
?>
<?php if ( have_posts() ) : ?>
\t<div class="archive-card-grid ipo-card-grid">
\t\t<?php while ( have_posts() ) : the_post(); ?>
\t\t\t<?php get_template_part( 'template-parts/archive-card' ); ?>
\t\t<?php endwhile; ?>
\t</div>

\t<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Posts pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
\t\t<?php
\t\techo paginate_links( array(
\t\t\t'prev_text' => __( '← Previous', 'ipobulletin' ),
\t\t\t'next_text' => __( 'Next →', 'ipobulletin' ),
\t\t\t'type'      => 'list',
\t\t\t'mid_size'  => 2,
\t\t) );
\t\t?>
\t</nav>
<?php else : ?>
\t<div class="empty-state-box">
\t\t<p><?php esc_html_e( 'No articles found in this archive.', 'ipobulletin' ); ?></p>
\t</div>
<?php endif; ?>
"""
    with open(os.path.join(parts_dir, "archive-grid.php"), "w", encoding="utf-8") as f:
        f.write(grid_php)
    print("Created template-parts/archive-grid.php")

    # 3. archive.php
    archive_php = """<?php
/**
 * IPO Bulletin v4 - Standard Archive Template (N28 §13)
 * Unified layout for /news/, IPO guides, category, tag, author, and date archives.
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
?>

<div class="container" style="padding:24px 0 48px;">
\t<header class="archive-header" style="margin-bottom:24px;">
\t\t<span class="badge-teal" style="margin-bottom:8px;">Editorial Archive</span>
\t\t<h1 class="hero-title"><?php the_archive_title(); ?></h1>
\t\t<?php the_archive_description( '<p class="hero-sub" style="margin-top:6px;">', '</p>' ); ?>
\t</header>

\t<?php if ( have_posts() ) : ?>
\t<div class="archive-card-grid ipo-card-grid">
\t\t<?php while ( have_posts() ) : the_post(); ?>
\t\t<?php
\t\t$post_id   = get_the_ID();
\t\t$permalink = get_permalink( $post_id );
\t\t$title     = get_the_title( $post_id );
\t\t$date      = get_the_date( 'j M Y', $post_id );
\t\t$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
\t\t$cat_name  = $cat ? $cat->name : 'IPO Analysis';
\t\t$cat_slug  = $cat ? strtolower( $cat->slug ) : 'ipo-analysis';
\t\t?>
\t\t<article class="archive-card ipo-card research-card" data-post-id="<?php echo esc_attr( $post_id ); ?>">
\t\t\t<a href="<?php echo esc_url( $permalink ); ?>" class="archive-card-media research-card-media" tabindex="-1" aria-hidden="true">
\t\t\t\t<?php echo function_exists( 'ipob_category_media_tile' ) ? ipob_category_media_tile( $post_id, $cat_name, $cat_slug ) : ( function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id ) : '' ); ?>
\t\t\t</a>
\t\t\t<div class="archive-card-body research-card-body">
\t\t\t\t<div class="archive-card-meta research-card-meta">
\t\t\t\t\t<?php echo ipob_primary_category_badge( $post_id, 'badge-teal', $cat_name ); ?>
\t\t\t\t\t<span class="archive-card-date research-card-date"><?php echo esc_html( $date ); ?></span>
\t\t\t\t</div>
\t\t\t\t<h3 class="archive-card-title research-card-title ipo-name">
\t\t\t\t\t<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
\t\t\t\t</h3>
\t\t\t</div>
\t\t</article>
\t\t<?php endwhile; ?>
\t</div>

\t<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Posts pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
\t\t<?php
\t\techo paginate_links( array(
\t\t\t'prev_text' => __( '← Previous', 'ipobulletin' ),
\t\t\t'next_text' => __( 'Next →', 'ipobulletin' ),
\t\t\t'type'      => 'list',
\t\t\t'mid_size'  => 2,
\t\t) );
\t\t?>
\t</nav>
\t<?php else : ?>
\t<div class="empty-state-box">
\t\t<p><?php esc_html_e( 'No articles found in this archive.', 'ipobulletin' ); ?></p>
\t</div>
\t<?php endif; ?>
</div>

<?php get_footer(); ?>
"""
    with open(os.path.join(theme_dir, "archive.php"), "w", encoding="utf-8") as f:
        f.write(archive_php)
    print("Updated archive.php")

    # 4. search.php
    search_path = os.path.join(theme_dir, "search.php")
    with open(search_path, "r", encoding="utf-8") as f:
        search_src = f.read().replace("\r\n", "\n")

    old_search_loop = """\t<?php elseif ( have_posts() ) : ?>
\t\t<div class="ipo-card-grid">
\t\t\t<?php while ( have_posts() ) : the_post(); ?>
\t\t\t<article class="ipo-card">
\t\t\t\t<?php // 4.0.7: one media helper (featured image, else the first image in the post). ?>
\t\t\t\t<?php echo ipob_card_media( get_the_ID(), 'medium_large', 0 === (int) $GLOBALS['wp_query']->current_post ); ?>
\t\t\t\t<div>
\t\t\t\t\t<?php echo ipob_primary_category_badge( get_the_ID(), 'badge-teal', 'IPO Analysis' ); ?>
\t\t\t\t\t<span class="post-meta-date"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></span>
\t\t\t\t\t<h3 class="ipo-name" style="font-size:16px; margin-bottom:8px;">
\t\t\t\t\t\t<a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
\t\t\t\t\t</h3>
\t\t\t\t\t<p style="font-size:14px; color:var(--text-muted); line-height:1.5;">
\t\t\t\t\t\t<?php echo esc_html( wp_trim_words( get_the_excerpt(), 25 ) ); ?>
\t\t\t\t\t</p>
\t\t\t\t</div>
\t\t\t\t<div style="margin-top:14px; font-size:13px; color:var(--brand-accent); font-weight:600;">
\t\t\t\t\t<a href="<?php the_permalink(); ?>" style="color:inherit; text-decoration:none;">Read Article →</a>
\t\t\t\t</div>
\t\t\t</article>
\t\t\t<?php endwhile; ?>
\t\t</div>

\t\t<div class="pagination-wrapper" style="margin-top:32px;">
\t\t\t<?php
\t\t\tthe_posts_pagination( array(
\t\t\t\t'mid_size'  => 2,
\t\t\t\t'prev_text' => __( '← Previous', 'ipobulletin' ),
\t\t\t\t'next_text' => __( 'Next →', 'ipobulletin' ),
\t\t\t) );
\t\t\t?>
\t\t</div>"""

    new_search_loop = """\t<?php elseif ( have_posts() ) : ?>
\t\t<div class="archive-card-grid ipo-card-grid">
\t\t\t<?php while ( have_posts() ) : the_post(); ?>
\t\t\t<?php
\t\t\t$post_id   = get_the_ID();
\t\t\t$permalink = get_permalink( $post_id );
\t\t\t$title     = get_the_title( $post_id );
\t\t\t$date      = get_the_date( 'j M Y', $post_id );
\t\t\t$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
\t\t\t$cat_name  = $cat ? $cat->name : 'IPO Analysis';
\t\t\t$cat_slug  = $cat ? strtolower( $cat->slug ) : 'market-analysis';
\t\t\t?>
\t\t\t<article class="archive-card ipo-card research-card" data-post-id="<?php echo esc_attr( $post_id ); ?>">
\t\t\t\t<a href="<?php echo esc_url( $permalink ); ?>" class="archive-card-media research-card-media" tabindex="-1" aria-hidden="true">
\t\t\t\t\t<?php echo function_exists( 'ipob_category_media_tile' ) ? ipob_category_media_tile( $post_id, $cat_name, $cat_slug ) : ( function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id ) : '' ); ?>
\t\t\t\t</a>
\t\t\t\t<div class="archive-card-body research-card-body">
\t\t\t\t\t<div class="archive-card-meta research-card-meta">
\t\t\t\t\t\t<?php echo ipob_primary_category_badge( $post_id, 'badge-teal', $cat_name ); ?>
\t\t\t\t\t\t<span class="archive-card-date research-card-date"><?php echo esc_html( $date ); ?></span>
\t\t\t\t\t</div>
\t\t\t\t\t<h3 class="archive-card-title research-card-title ipo-name">
\t\t\t\t\t\t<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
\t\t\t\t\t</h3>
\t\t\t\t</div>
\t\t\t</article>
\t\t\t<?php endwhile; ?>
\t\t</div>

\t\t<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Search results pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
\t\t\t<?php
\t\t\techo paginate_links( array(
\t\t\t\t'prev_text' => __( '← Previous', 'ipobulletin' ),
\t\t\t\t'next_text' => __( 'Next →', 'ipobulletin' ),
\t\t\t\t'type'      => 'list',
\t\t\t\t'mid_size'  => 2,
\t\t\t) );
\t\t\t?>
\t\t</nav>"""

    assert old_search_loop in search_src, "old_search_loop not found"
    search_src = search_src.replace(old_search_loop, new_search_loop, 1)
    with open(search_path, "w", encoding="utf-8") as f:
        f.write(search_src)
    print("Updated search.php")

    # 5. page-news.php
    news_php = """<?php
/**
 * Template Name: News Archive
 * IPO Bulletin v4 - News Archive Page (N28 §13)
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$paged = get_query_var( 'paged' ) ? (int) get_query_var( 'paged' ) : ( get_query_var( 'page' ) ? (int) get_query_var( 'page' ) : 1 );
$news_query = new WP_Query( array(
\t'post_type'      => 'post',
\t'post_status'    => 'publish',
\t'posts_per_page' => 12,
\t'paged'          => $paged,
) );
?>
<div class="container" style="padding:24px 0 48px;">
\t<header class="archive-header" style="margin-bottom:24px;">
\t\t<span class="badge-teal" style="margin-bottom:8px;">Market Intelligence</span>
\t\t<h1 class="hero-title">IPO News &amp; Market Analysis</h1>
\t\t<p class="hero-sub" style="margin-top:6px;">Latest news, grey market movement, regulatory filings, and deep-dive IPO research.</p>
\t</header>

\t<?php if ( $news_query->have_posts() ) : ?>
\t<div class="archive-card-grid ipo-card-grid">
\t\t<?php while ( $news_query->have_posts() ) : $news_query->the_post(); ?>
\t\t\t<?php
\t\t\t$post_id   = get_the_ID();
\t\t\t$permalink = get_permalink( $post_id );
\t\t\t$title     = get_the_title( $post_id );
\t\t\t$date      = get_the_date( 'j M Y', $post_id );
\t\t\t$cat       = function_exists( 'ipob_get_primary_category' ) ? ipob_get_primary_category( $post_id ) : null;
\t\t\t$cat_name  = $cat ? $cat->name : 'IPO News';
\t\t\t$cat_slug  = $cat ? strtolower( $cat->slug ) : 'ipo-news';
\t\t\t?>
\t\t\t<article class="archive-card ipo-card research-card" data-post-id="<?php echo esc_attr( $post_id ); ?>">
\t\t\t\t<a href="<?php echo esc_url( $permalink ); ?>" class="archive-card-media research-card-media" tabindex="-1" aria-hidden="true">
\t\t\t\t\t<?php echo function_exists( 'ipob_category_media_tile' ) ? ipob_category_media_tile( $post_id, $cat_name, $cat_slug ) : ( function_exists( 'ipob_card_media' ) ? ipob_card_media( $post_id ) : '' ); ?>
\t\t\t\t</a>
\t\t\t\t<div class="archive-card-body research-card-body">
\t\t\t\t\t<div class="archive-card-meta research-card-meta">
\t\t\t\t\t\t<?php echo ipob_primary_category_badge( $post_id, 'badge-teal', $cat_name ); ?>
\t\t\t\t\t\t<span class="archive-card-date research-card-date"><?php echo esc_html( $date ); ?></span>
\t\t\t\t\t</div>
\t\t\t\t<h3 class="archive-card-title research-card-title ipo-name">
\t\t\t\t\t<a href="<?php echo esc_url( $permalink ); ?>"><?php echo esc_html( $title ); ?></a>
\t\t\t\t</h3>
\t\t\t</div>
\t\t</article>
\t\t<?php endwhile; wp_reset_postdata(); ?>
\t</div>

\t<nav class="archive-pagination-wrap" aria-label="<?php esc_attr_e( 'Posts pagination', 'ipobulletin' ); ?>" style="margin-top:36px;">
\t\t<?php
\t\techo paginate_links( array(
\t\t\t'total'     => $news_query->max_num_pages,
\t\t\t'current'   => $paged,
\t\t\t'prev_text' => __( '← Previous', 'ipobulletin' ),
\t\t\t'next_text' => __( 'Next →', 'ipobulletin' ),
\t\t\t'type'      => 'list',
\t\t\t'mid_size'  => 2,
\t\t) );
\t\t?>
\t</nav>
\t<?php else : ?>
\t<div class="empty-state-box">
\t\t<p><?php esc_html_e( 'No news articles found.', 'ipobulletin' ); ?></p>
\t</div>
\t<?php endif; ?>
</div>
<?php get_footer(); ?>
"""
    with open(os.path.join(theme_dir, "page-news.php"), "w", encoding="utf-8") as f:
        f.write(news_php)
    print("Created page-news.php")

    # 6. functions.php - add pre_get_posts handler for 12 posts per page
    fn_path = os.path.join(theme_dir, "functions.php")
    with open(fn_path, "r", encoding="utf-8") as f:
        fn_src = f.read().replace("\r\n", "\n")

    pre_get_posts_code = """
/**
 * N28 §13: Enforce 12 posts per page for standard archive queries (archives, search, home).
 *
 * @param WP_Query $query The main WP_Query instance.
 */
function ipob_archive_posts_per_page( $query ) {
\tif ( ! is_admin() && $query->is_main_query() ) {
\t\tif ( $query->is_archive() || $query->is_search() || $query->is_home() ) {
\t\t\t$query->set( 'posts_per_page', 12 );
\t\t}
\t}
}
add_action( 'pre_get_posts', 'ipob_archive_posts_per_page' );
"""
    if "ipob_archive_posts_per_page" not in fn_src:
        fn_src += pre_get_posts_code
        with open(fn_path, "w", encoding="utf-8") as f:
            f.write(fn_src)
        print("Updated functions.php with ipob_archive_posts_per_page")
    else:
        print("ipob_archive_posts_per_page already in functions.php")

    # 7. style.css - Add archive grid, responsive breakpoints and pagination
    css_path = os.path.join(theme_dir, "style.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css_src = f.read().replace("\r\n", "\n")

    archive_css = """
/* ==========================================================================
   N28 §13: Standard Archive Layout (12 cards/page: 4x3 desktop, 3 large tablet, 2 tablet, 1 phone)
   ========================================================================== */

.archive-card-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
}

.archive-card {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 12px;
  padding: 10px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm, 8px);
  background: var(--bg-card);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
  overflow: hidden;
}

.archive-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.archive-card-media {
  display: block;
  width: 96px;
  height: 54px; /* 16:9 aspect ratio */
  aspect-ratio: 16 / 9;
  flex-shrink: 0;
  border-radius: 6px;
  overflow: hidden;
  background: var(--bg-surface);
}

.archive-card-media img,
.archive-card-media .card-category-tile {
  width: 100%;
  height: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  display: flex;
  align-items: center;
  justify-content: center;
}

.archive-card-body {
  padding: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  flex-grow: 1;
  min-width: 0;
  gap: 4px;
}

.archive-card-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 11px;
}

.archive-card-date {
  color: var(--text-muted);
  font-size: 11px;
  white-space: nowrap;
}

.archive-card-title {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.35;
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.archive-card-title a {
  color: var(--text-main);
  text-decoration: none;
}

.archive-card-title a:hover {
  color: var(--brand-accent);
}

/* Tablet (2 columns): cards stack thumbnail on top */
@media (min-width: 600px) {
  .archive-card-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 16px;
  }
  .archive-card {
    flex-direction: column;
    align-items: stretch;
    padding: 0;
    height: 100%;
  }
  .archive-card-media {
    width: 100%;
    height: auto;
    aspect-ratio: 16 / 9;
    border-radius: 0;
  }
  .archive-card-body {
    padding: 10px 12px;
    gap: 6px;
  }
}

/* Large Tablet (3 columns) */
@media (min-width: 768px) {
  .archive-card-grid {
    grid-template-columns: repeat(3, 1fr);
    gap: 16px;
  }
}

/* Desktop (4 columns: 4 x 3 = 12 cards) */
@media (min-width: 1024px) {
  .archive-card-grid {
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
  }
}

/* Pagination Styling */
.archive-pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 36px;
}

.archive-pagination-wrap ul.page-numbers {
  display: flex;
  list-style: none;
  padding: 0;
  margin: 0;
  gap: 6px;
  align-items: center;
  flex-wrap: wrap;
}

.archive-pagination-wrap .page-numbers {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 38px;
  height: 38px;
  padding: 0 12px;
  border-radius: 6px;
  border: 1px solid var(--border-color);
  background: var(--bg-surface);
  color: var(--text-main);
  text-decoration: none;
  font-size: 13.5px;
  font-weight: 500;
  transition: all 0.15s ease;
}

.archive-pagination-wrap .page-numbers.current {
  background: var(--brand-accent);
  color: #ffffff;
  border-color: var(--brand-accent);
  font-weight: 700;
}

.archive-pagination-wrap .page-numbers:hover:not(.current) {
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
  border-color: var(--text-muted);
}
"""
    if "N28 §13: Standard Archive Layout" not in css_src:
        css_src += archive_css
        with open(css_path, "w", encoding="utf-8") as f:
            f.write(css_src)
        print("Updated style.css with archive layout rules")
    else:
        print("Archive layout rules already in style.css")

if __name__ == "__main__":
    apply_part13()
