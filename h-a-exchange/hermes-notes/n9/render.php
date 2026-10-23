<?php
/**
 * N9 markup proof (NOT WordPress): renders the real front-page.php / archive.php / search.php
 * through the same WordPress stub the theme tests use, so the markup and CSS can be looked at.
 *
 *   php h-a-exchange/hermes-notes/n9/render.php front|archive|search > page.html
 */
error_reporting( E_ALL & ~E_DEPRECATED );

$theme = __DIR__ . '/../../../wp-theme/ipobulletin-v4';
$mode  = $argv[1] ?? 'front';

define( 'ABSPATH', __DIR__ . '/' );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'MINUTE_IN_SECONDS', 60 );
define( 'DAY_IN_SECONDS', 86400 );
define( 'WEEK_IN_SECONDS', 604800 );

class WP_Term { public $term_id; public $name; public $slug;
	public function __construct( $i, $n, $s ) { $this->term_id = $i; $this->name = $n; $this->slug = $s; } }
class WP_Error { public function get_error_message() { return ''; } }

$GLOBALS['ipob_test'] = array(
	'posts' => array( (object) array( 'ID' => 101 ), (object) array( 'ID' => 102 ), (object) array( 'ID' => 103 ) ),
	'categories' => array(),
	'filters' => array(),
	'current_id' => 101,
);

function is_wp_error( $t ) { return false; }
function is_admin() { return false; }
function add_action( ...$a ) {}
function add_filter( $tag, $cb, $p = 10, $a = 1 ) { $GLOBALS['ipob_test']['filters'][ $tag ][] = $cb; return true; }
function add_shortcode( ...$a ) {}
function add_theme_support( ...$a ) {}
function register_nav_menus( ...$a ) {}
function wp_enqueue_style( ...$a ) {}
function wp_enqueue_script( ...$a ) {}
function wp_localize_script( ...$a ) {}
function admin_url( $p = '' ) { return '#'; }
function wp_create_nonce( $a = '' ) { return 'n'; }
function get_stylesheet_uri() { return 'style.css'; }
function get_template_directory_uri() { return '.'; }
function home_url( $p = '/' ) { return $p; }
function apply_filters( $tag, $value ) {
	foreach ( $GLOBALS['ipob_test']['filters'][ $tag ] ?? array() as $cb ) { $value = call_user_func( $cb, $value ); }
	return $value;
}
function get_template_directory() {
	static $dir = null;
	if ( $dir ) { return $dir; }
	$dir = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'ipob-n9-stub';
	@mkdir( $dir . '/inc', 0777, true );
	foreach ( array( 'class-ipo-data', 'admin-settings', 'market-pulse', 'ipo-watch', 'live-prices', 'spotlight',
		'market-status', 'live-indices', 'market-movers', 'ipo-performance', 'ipo-core', 'crypto', 'ticker-news',
		'stock-action', 'cron-refresh', 'markets-extra' ) as $f ) {
		$p = $dir . '/inc/' . $f . '.php';
		if ( ! file_exists( $p ) ) { file_put_contents( $p, "<?php\n" ); }
	}
	return $dir;
}
function esc_html( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES, 'UTF-8' ); }
function esc_attr( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES, 'UTF-8' ); }
function esc_url( $u ) { return $u; }
function esc_html__( $t, $d = '' ) { return $t; }
function esc_html_e( $t, $d = '' ) { echo $t; }
function __( $t, $d = '' ) { return $t; }
function _n( $s, $p, $n, $d = '' ) { return 1 === (int) $n ? $s : $p; }
function get_header() {}
function get_footer() {}
function get_posts( $a = array() ) { return $GLOBALS['ipob_test']['posts']; }
function get_the_ID() { return (int) $GLOBALS['ipob_test']['current_id']; }
function get_permalink( $id = 0 ) { return '/post-' . (int) $id . '/'; }
function get_the_title( $id = 0 ) { return 'Nifty closes above 25,000 as banks rally'; }
function get_the_date( $f = '', $id = 0 ) { return '23 Oct 2026'; }
function get_the_excerpt( $id = 0 ) { return 'A sample standfirst for the theme preview, long enough to wrap onto a second line on mobile.'; }
function wp_trim_words( $t, $n = 55, $m = null ) { return $t; }
function has_post_thumbnail( $id = 0 ) { return false; }
function get_the_post_thumbnail( $id = 0, $s = '', $a = array() ) { return ''; }
function get_post_meta( $id, $k, $s = false ) { return ''; }
function wp_date( $f, $t = null, $z = null ) { return '23 Oct 2026, 6:00 PM IST'; }
function current_time( $t, $g = 0 ) { return time(); }
function get_category_link( $term_id ) { return '/category/x/'; }
function get_category_by_slug( $s ) { return false; }
function get_term( $i, $t = 'category' ) { return null; }
function get_the_category( $id = 0 ) { return $GLOBALS['ipob_test']['categories'][ (int) $id ] ?? array(); }
function is_search() { return 'search' === ( $GLOBALS['ipob_render_mode'] ?? '' ); }
function get_query_var_none() {}
function get_search_query( $e = true ) { return 'jio'; }
function get_query_var( $k, $d = '' ) { return $d; }
function ipob_test_found() { return 3; }
function have_posts() { return false; }
function the_post() {}
function get_avatar_url( ...$a ) { return ''; }
function wp_nav_menu( ...$a ) {}
function has_nav_menu( $l ) { return false; }
function is_front_page() { return true; }
function is_home() { return false; }
function is_singular() { return false; }
function is_archive() { return 'archive' === ( $GLOBALS['ipob_render_mode'] ?? '' ); }
function get_the_archive_title() { return 'IPO Guides'; }
function get_the_archive_description() { return ''; }
function paginate_links( ...$a ) { return ''; }
function the_posts_pagination( ...$a ) { echo '<div class="pagination"></div>'; }
function get_next_posts_link( ...$a ) { return ''; }
function get_previous_posts_link( ...$a ) { return ''; }
function esc_html_x( $t, $c, $d = '' ) { return $t; }
function wp_kses_post( $t ) { return $t; }
function get_bloginfo( $k = '' ) { return 'IPO Bulletin'; }
function is_active_sidebar( $s ) { return false; }
function dynamic_sidebar( $s ) { return false; }


function get_the_time( $f = '', $post = null ) { return '10:30'; }
function get_the_modified_date( $f = '', $id = 0 ) { return '23 Oct 2026'; }
function the_title() { echo get_the_title(); }
function the_permalink() { echo get_permalink(); }
function the_excerpt() { echo get_the_excerpt(); }
function the_content() { echo '<p>Sample body copy.</p>'; }
function the_date( $f = '', $b = '', $a = true, $post = null ) { echo get_the_date(); }
function get_the_category_list( $s = ', ' ) { return ''; }
function get_the_tags() { return false; }
function wp_get_theme() { return new class { public function get( $k ) { return '4.0.6'; } }; }
function is_paged() { return false; }
function get_query_var_paged() { return 1; }
function get_option( $k, $d = false ) { return $d; }
function get_transient( $k ) { return false; }
function set_transient( ...$a ) { return true; }
function wp_remote_get( ...$a ) { return array(); }
function wp_remote_retrieve_response_code( $r ) { return 0; }
function wp_remote_retrieve_body( $r ) { return ''; }
function sanitize_title( $t ) { return preg_replace( '/[^a-z0-9-]/', '-', strtolower( (string) $t ) ); }
function get_the_post_thumbnail_url( ...$a ) { return ''; }
function wp_nonce_url( $u, $a = '' ) { return $u; }
function wp_json_encode( $v ) { return json_encode( $v ); }
function number_format_i18n( $n, $d = 0 ) { return number_format( (float) $n, $d ); }
function wp_trim_words_more( ...$a ) { return ''; }
function get_field( ...$a ) { return ''; }
function aioso() { return null; }
function yoast() { return null; }


function the_archive_title() { echo 'IPO Guides'; }
function the_archive_description() { echo 'Evergreen explainers on how Indian IPOs work.'; }
function get_the_posts_pagination( ...$a ) { return ''; }
function wp_reset_postdata() {}
function get_post_type_archive_link( $t ) { return '#'; }
$GLOBALS['wp_query'] = new class { public $found_posts = 3; public $post_count = 3; };
$GLOBALS['ipob_render_mode'] = $mode;
$GLOBALS['ipob_test']['categories'] = array(
	101 => array( new WP_Term( 23, 'Market Analysis', 'market-analysis' ) ),
	102 => array( new WP_Term( 26, 'IPO Guides', 'ipo-guides' ) ),
	103 => array( new WP_Term( 27, 'IPO News', 'ipo-news' ) ),
);

require_once $theme . '/functions.php';

// A stand-in IPOB_Data so the cards have an open issue with a GMP and a missing lot size.
class IPOB_Data {
	public static function get_open_ipos() {
		return array(
			array( 'name' => 'Jio Platforms Limited', 'board' => 'Mainboard', 'price_band' => '1065-1119',
				'lot_size' => '12', 'subscription' => '3.13', 'gmp' => '258.5', 'gmp_updated' => '23 Oct 2026, 6:00 PM IST' ),
			array( 'name' => 'Paras Healthcare Limited', 'board' => 'Mainboard', 'price_band' => '660-693',
				'lot_size' => '', 'subscription' => '0.23', 'gmp' => '10.5', 'gmp_updated' => '' ),
			array( 'name' => 'Core4 Engineers', 'board' => 'SME', 'price_band' => '88-93',
				'lot_size' => '1600', 'subscription' => '1.02', 'gmp' => '', 'gmp_updated' => '' ),
		);
	}
	public static function get_upcoming_ipos( $n = 10 ) { return array(); }
}
?>
<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>N9 markup proof — <?php echo esc_html( $mode ); ?></title>
<link rel="stylesheet" href="style.css">
<style>
	body { background: var(--bg-page, #f8fafc); }
</style>
</head>
<body>
<?php
if ( 'front' === $mode ) {
	include $theme . '/front-page.php';
} elseif ( 'archive' === $mode ) {
	// archive.php loops over have_posts(); give it one card by pre-rendering a single loop pass.
	$GLOBALS['ipob_render_mode'] = 'archive';
	include $theme . '/archive.php';
} else {
	include $theme . '/search.php';
}
?>
</body>
</html>
