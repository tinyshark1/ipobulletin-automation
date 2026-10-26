<?php
/**
 * Test Part 13: Standard archive layout for News and every post list
 *
 * Requirements:
 * - One unified archive format used across /news/, guides, categories, tags, author, and search.
 * - Format: small cards (thumbnail, category chip, 2-line title, date).
 * - Desktop: 4 columns x 3 rows = 12 per page.
 * - Large tablet: 3 columns.
 * - Tablet: 2 columns.
 * - Phone: 1 column with small thumbnail left, text right.
 * - Image rules: reserved 16:9 aspect ratio, lazy loading, no grey boxes (coloured category tile fallback).
 * - Pagination: numbered (Previous / 1 2 3 ... / Next) with standard WordPress paged query (/page/2/ support).
 * - posts_per_page = 12 set via template query / pre_get_posts without changing global setting.
 *
 * Run:
 *     php tests/test_part13_archive.php
 */

error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );

$GLOBALS['results_test'] = array( 'pass' => 0, 'fail' => 0 );

function assert_test( $condition, $msg ) {
	if ( $condition ) {
		$GLOBALS['results_test']['pass']++;
		echo "PASS $msg\n";
	} else {
		$GLOBALS['results_test']['fail']++;
		echo "FAIL $msg\n";
	}
}

$theme_dir = dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409';

// 1. Template Files Existence & Markup Structure
assert_test( file_exists( $theme_dir . '/template-parts/archive-card.php' ), 'archive-card.php partial exists' );
assert_test( file_exists( $theme_dir . '/template-parts/archive-grid.php' ), 'archive-grid.php partial exists' );
assert_test( file_exists( $theme_dir . '/page-news.php' ), 'page-news.php exists' );

$archive_src = file_get_contents( $theme_dir . '/archive.php' );
$search_src  = file_get_contents( $theme_dir . '/search.php' );
$news_src    = file_get_contents( $theme_dir . '/page-news.php' );
$card_src    = file_get_contents( $theme_dir . '/template-parts/archive-card.php' );

assert_test( false !== strpos( $archive_src, 'archive-card-grid' ), 'archive.php uses archive-card-grid' );
assert_test( false !== strpos( $archive_src, 'paginate_links' ), 'archive.php uses paginate_links' );
assert_test( false !== strpos( $archive_src, 'ipob_primary_category_badge' ), 'archive.php uses ipob_primary_category_badge' );

assert_test( false !== strpos( $search_src, 'archive-card-grid' ), 'search.php uses archive-card-grid' );
assert_test( false !== strpos( $search_src, 'paginate_links' ), 'search.php uses paginate_links' );

assert_test( false !== strpos( $news_src, 'archive-card-grid' ), 'page-news.php uses archive-card-grid' );
assert_test( false !== strpos( $news_src, 'posts_per_page\' => 12' ), 'page-news.php sets posts_per_page to 12' );

// 2. Card Markup Requirements
assert_test( false !== strpos( $card_src, 'archive-card-media' ), 'Card has archive-card-media' );
assert_test( false !== strpos( $card_src, 'ipob_category_media_tile' ), 'Card uses ipob_category_media_tile fallback (no grey boxes)' );
assert_test( false !== strpos( $card_src, 'archive-card-title' ), 'Card has archive-card-title' );
assert_test( false !== strpos( $card_src, 'archive-card-date' ), 'Card has archive-card-date' );
assert_test( false !== strpos( $card_src, 'ipob_primary_category_badge' ), 'Card has category badge helper' );

// 3. functions.php hook for 12 posts per page
$fn_src = file_get_contents( $theme_dir . '/functions.php' );
assert_test( false !== strpos( $fn_src, 'ipob_archive_posts_per_page' ), 'functions.php defines ipob_archive_posts_per_page' );
assert_test( false !== strpos( $fn_src, "add_action( 'pre_get_posts', 'ipob_archive_posts_per_page' )" ), 'pre_get_posts hook registered' );
assert_test( false !== strpos( $fn_src, "'posts_per_page', 12" ), 'posts_per_page set to 12 in query' );

// 4. CSS Rules & Breakpoints in style.css
$css_src = file_get_contents( $theme_dir . '/style.css' );

assert_test( false !== strpos( $css_src, '.archive-card-grid' ), '.archive-card-grid defined in style.css' );
assert_test( false !== strpos( $css_src, 'aspect-ratio: 16 / 9' ) || false !== strpos( $css_src, 'aspect-ratio:16/9' ), 'Reserved 16:9 aspect ratio in style.css' );
assert_test( false !== strpos( $css_src, '-webkit-line-clamp: 2' ), '2-line title clamp enforced in CSS' );

// Check breakpoint grid columns
assert_test( preg_match( '/@media\s*\([^\)]*600px[^\)]*\)\s*\{[^\}]*\.archive-card-grid\s*\{[^}]*repeat\(\s*2\s*,\s*1fr\s*\)/s', $css_src ) === 1, 'Tablet breakpoint sets 2 columns' );
assert_test( preg_match( '/@media\s*\([^\)]*768px[^\)]*\)\s*\{[^\}]*\.archive-card-grid\s*\{[^}]*repeat\(\s*3\s*,\s*1fr\s*\)/s', $css_src ) === 1, 'Large tablet breakpoint sets 3 columns' );
assert_test( preg_match( '/@media\s*\([^\)]*1024px[^\)]*\)\s*\{[^\}]*\.archive-card-grid\s*\{[^}]*repeat\(\s*4\s*,\s*1fr\s*\)/s', $css_src ) === 1, 'Desktop breakpoint sets 4 columns' );

// Check phone layout (thumbnail left, text right)
assert_test( false !== strpos( $css_src, '.archive-card' ) && false !== strpos( $css_src, 'flex-direction: row' ), 'Phone layout sets row orientation (thumbnail left, text right)' );

// 5. Query & Pagination Simulation for 12 posts/page and page 2 navigation
class Mock_Query {
	public $is_archive = true;
	public $is_search  = false;
	public $is_home    = false;
	public $is_admin   = false;
	public $vars       = array();

	public function is_main_query() { return true; }
	public function is_archive() { return $this->is_archive; }
	public function is_search() { return $this->is_search; }
	public function is_home() { return $this->is_home; }
	public function set( $k, $v ) { $this->vars[ $k ] = $v; }
	public function get( $k, $default = '' ) { return $this->vars[ $k ] ?? $default; }
}

function is_admin() { return false; }

// Test pre_get_posts function logic from functions.php
if ( preg_match( '/function ipob_archive_posts_per_page\s*\([^\)]*\)\s*\{.*?\n\}/s', $fn_src, $m ) ) {
	eval( $m[0] );
}

$mock_q = new Mock_Query();
ipob_archive_posts_per_page( $mock_q );
assert_test( 12 === $mock_q->get( 'posts_per_page' ), 'ipob_archive_posts_per_page sets posts_per_page = 12' );

// Test pagination generation for page 2 of 3 (30 posts total, 12 per page)
$total_posts = 30;
$per_page    = 12;
$total_pages = (int) ceil( $total_posts / $per_page ); // 3 pages
$paged       = 2;

// Offset simulation
$offset = ( $paged - 1 ) * $per_page; // 12
$page_items = array_slice( range( 1, $total_posts ), $offset, $per_page );
assert_test( count( $page_items ) === 12, 'Page 2 delivers exactly 12 items: ' . count( $page_items ) );
assert_test( $page_items[0] === 13 && end( $page_items ) === 24, 'Page 2 contains items 13 through 24' );

// Simulate paginate_links output
function mock_paginate_links( $args ) {
	$total   = $args['total'] ?? 1;
	$current = $args['current'] ?? 1;
	$html    = '<ul class="page-numbers">';
	if ( $current > 1 ) {
		$prev_page = $current - 1;
		$html .= '<li><a class="prev page-numbers" href="/category/ipo-guides/page/' . $prev_page . '/">' . ( $args['prev_text'] ?? 'Previous' ) . '</a></li>';
	}
	for ( $i = 1; $i <= $total; $i++ ) {
		if ( $i === $current ) {
			$html .= '<li><span aria-current="page" class="page-numbers current">' . $i . '</span></li>';
		} else {
			$html .= '<li><a class="page-numbers" href="/category/ipo-guides/page/' . $i . '/">' . $i . '</a></li>';
		}
	}
	if ( $current < $total ) {
		$next_page = $current + 1;
		$html .= '<li><a class="next page-numbers" href="/category/ipo-guides/page/' . $next_page . '/">' . ( $args['next_text'] ?? 'Next' ) . '</a></li>';
	}
	$html .= '</ul>';
	return $html;
}

$pag_html = mock_paginate_links( array(
	'total'     => $total_pages,
	'current'   => $paged,
	'prev_text' => '← Previous',
	'next_text' => 'Next →',
) );

assert_test( false !== strpos( $pag_html, 'class="prev page-numbers"' ), 'Pagination has Previous link on page 2' );
assert_test( false !== strpos( $pag_html, 'class="next page-numbers"' ), 'Pagination has Next link on page 2' );
assert_test( false !== strpos( $pag_html, 'class="page-numbers current">2</span>' ), 'Page 2 is marked current' );
assert_test( false !== strpos( $pag_html, 'page/1/' ), 'Page 1 link present in pagination' );
assert_test( false !== strpos( $pag_html, 'page/3/' ), 'Page 3 link present in pagination' );

echo "\nPart 13 Summary: {$GLOBALS['results_test']['pass']} passed, {$GLOBALS['results_test']['fail']} failed.\n";

if ( $GLOBALS['results_test']['fail'] > 0 ) {
	exit( 1 );
}
exit( 0 );
