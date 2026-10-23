<?php
/**
 * N1-FIX tests: home-page post-card category badges and empty-search document title.
 *
 * Runs the real theme code (functions.php + front-page.php) against a minimal
 * WordPress stub, so no WordPress install, database or network is needed.
 *
 * Usage: php tests/test_theme_n1_badge_title.php
 * Exit code 0 = all assertions passed.
 */

error_reporting( E_ALL );

define( 'ABSPATH', __DIR__ . '/' );

// Optional sub-mode (used to simulate AIOSEO present/absent, since PHP cannot
// undefine a function inside one process).
$ipob_test_mode = $argv[1] ?? 'main';

/* ---------------------------------------------------------------------------
 * 1. Minimal WordPress stubs
 * ------------------------------------------------------------------------- */

$GLOBALS['ipob_test'] = array(
	'posts'       => array(),
	'categories'  => array(), // post_id => array of WP_Term
	'is_search'   => false,
	'search_q'    => '',
	'filters'     => array(),
);

class WP_Term {
	public $term_id;
	public $name;
	public $slug;
	public function __construct( $term_id, $name, $slug ) {
		$this->term_id = $term_id;
		$this->name    = $name;
		$this->slug    = $slug;
	}
}

function is_wp_error( $thing ) { return false; }
function is_admin() { return false; }

function add_action( ...$a ) {}
function add_filter( $tag, $cb, $prio = 10, $args = 1 ) {
	$GLOBALS['ipob_test']['filters'][ $tag ][] = $cb;
	return true;
}
function add_shortcode( ...$a ) {}
function add_theme_support( ...$a ) {}
function register_nav_menus( ...$a ) {}
function wp_enqueue_style( ...$a ) {}
function wp_enqueue_script( ...$a ) {}
function wp_localize_script( ...$a ) {}
function admin_url( $p = '' ) { return 'https://ipobulletin.com/wp-admin/' . $p; }
function wp_create_nonce( $a = '' ) { return 'testnonce'; }
function get_stylesheet_uri() { return 'https://ipobulletin.com/style.css'; }
function get_template_directory_uri() { return 'https://ipobulletin.com/wp-content/themes/ipobulletin-v4'; }
function home_url( $path = '/' ) { return 'https://ipobulletin.com' . $path; }

// Theme directory stub: functions.php require_once's inc/*.php, so provide empty files.
function ipob_test_theme_dir() {
	static $dir = null;
	if ( null !== $dir ) {
		return $dir;
	}
	$dir = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'ipob-theme-stub';
	$inc = $dir . DIRECTORY_SEPARATOR . 'inc';
	if ( ! is_dir( $inc ) ) {
		mkdir( $inc, 0777, true );
	}
	foreach ( array(
		'class-ipo-data', 'admin-settings', 'market-pulse', 'ipo-watch', 'live-prices',
		'spotlight', 'market-status', 'live-indices', 'market-movers', 'ipo-performance',
		'ipo-core', 'crypto', 'ticker-news', 'stock-action', 'cron-refresh', 'markets-extra',
	) as $file ) {
		$path = $inc . DIRECTORY_SEPARATOR . $file . '.php';
		if ( ! file_exists( $path ) ) {
			file_put_contents( $path, "<?php\n" );
		}
	}
	return $dir;
}
function get_template_directory() { return ipob_test_theme_dir(); }

// Escaping / URL helpers (mirror WordPress behaviour closely enough for assertions).
function esc_html( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES, 'UTF-8' ); }
function esc_attr( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES, 'UTF-8' ); }
function esc_url( $u ) { return $u; }
function esc_url_raw( $u ) { return $u; }
function esc_html__( $t, $d = '' ) { return $t; }
function esc_html_e( $t, $d = '' ) { echo $t; }
function __( $t, $d = '' ) { return $t; }

// Post helpers, driven by $GLOBALS['ipob_test']['posts'].
function get_header() {}
function get_footer() {}
function get_posts( $args = array() ) { return $GLOBALS['ipob_test']['posts']; }
function get_permalink( $id ) { return 'https://ipobulletin.com/p/' . (int) $id . '/'; }
function get_the_title( $id ) { return 'Title ' . (int) $id; }
function get_the_date( $fmt, $id = 0 ) { return '23 Oct 2026'; }
function get_the_excerpt( $id ) { return 'Excerpt for post ' . (int) $id; }
function get_the_time( $fmt, $post = null ) { return '10:30'; }
function get_post_meta( $id, $key, $single = false ) { return ''; }
function has_post_thumbnail( $id ) { return false; }
function get_the_post_thumbnail( $id, $size = '', $attr = array() ) { return ''; }
function wp_trim_words( $text, $num = 55, $more = null ) { return $text; }
function wp_date( $fmt, $ts = null, $tz = null ) { return '23 Oct 2026, 10:30'; }
function current_time( $type, $gmt = 0 ) { return 0; }

function get_the_category( $post_id = 0 ) {
	return $GLOBALS['ipob_test']['categories'][ (int) $post_id ] ?? array();
}
function get_category_link( $term_id ) {
	foreach ( $GLOBALS['ipob_test']['categories'] as $cats ) {
		foreach ( $cats as $c ) {
			if ( (int) $c->term_id === (int) $term_id ) {
				return 'https://ipobulletin.com/category/' . $c->slug . '/';
			}
		}
	}
	return 'https://ipobulletin.com/category/' . (int) $term_id . '/';
}
function get_category_by_slug( $slug ) {
	foreach ( $GLOBALS['ipob_test']['categories'] as $cats ) {
		foreach ( $cats as $c ) {
			if ( $c->slug === $slug ) {
				return $c;
			}
		}
	}
	return false;
}
function get_term( $term_id, $taxonomy = 'category' ) {
	foreach ( $GLOBALS['ipob_test']['categories'] as $cats ) {
		foreach ( $cats as $c ) {
			if ( (int) $c->term_id === (int) $term_id ) {
				return $c;
			}
		}
	}
	return null;
}

// Search helpers, driven by globals.
function is_search() { return (bool) $GLOBALS['ipob_test']['is_search']; }
function get_search_query( $escaped = true ) { return $GLOBALS['ipob_test']['search_q']; }

/* ---------------------------------------------------------------------------
 * 2. Load the real theme code
 * ------------------------------------------------------------------------- */

$theme = __DIR__ . '/../wp-theme/ipobulletin-v4';
require_once $theme . '/functions.php';

/* ---------------------------------------------------------------------------
 * 2b. AIOSEO simulation modes (each runs in its own process)
 * ------------------------------------------------------------------------- */

if ( 'main' !== $ipob_test_mode ) {
	// Every mode starts from the same fixture: Uncategorized + IPO Guides.
	$GLOBALS['ipob_test']['categories'] = array(
		102 => array(
			new WP_Term( 1, 'Uncategorized', 'uncategorized' ),
			new WP_Term( 26, 'IPO Guides', 'ipo-guides' ),
		),
	);

	if ( 'aioseo_missing' !== $ipob_test_mode ) {
		// Mimics aioseo()->standalone->primaryTerm as in AIOSEO 5.0.4.
		function aioseo() {
			$primary = new class {
				public function getPrimaryTerm( $post_id, $taxonomy ) {
					if ( 'aioseo_throws' === $GLOBALS['ipob_test_mode'] ) {
						throw new RuntimeException( 'AIOSEO exploded' );
					}
					if ( 'aioseo_ok' === $GLOBALS['ipob_test_mode'] ) {
						return new WP_Term( 24, 'Expert Opinions', 'expert-opinions' );
					}
					return false; // Lite behaviour
				}
			};
			if ( 'aioseo_no_method' === $GLOBALS['ipob_test_mode'] ) {
				$primary = new stdClass(); // no getPrimaryTerm() at all
			}
			$standalone = new stdClass();
			$standalone->primaryTerm = $primary;
			$root = new stdClass();
			$root->standalone = $standalone;
			return $root;
		}
	}

	$GLOBALS['ipob_test_mode'] = $ipob_test_mode;
	$resolved = ipob_get_primary_category( 102 );
	$got      = $resolved ? $resolved->name : '(null)';
	$expect   = ( 'aioseo_ok' === $ipob_test_mode ) ? 'Expert Opinions' : 'IPO Guides';
	$pass     = ( $got === $expect );

	echo ( $pass ? 'PASS  ' : 'FAIL  ' ) . "mode {$ipob_test_mode}: primary category = {$got} (expected {$expect})\n";
	exit( $pass ? 0 : 1 );
}

// Expose the mode to the anonymous class above.
$GLOBALS['ipob_test_mode'] = $ipob_test_mode;

/**
 * Render front-page.php and return its output.
 */
function ipob_test_render_front_page() {
	global $theme;
	ob_start();
	include __DIR__ . '/../wp-theme/ipobulletin-v4/front-page.php';
	return ob_get_clean();
}

/* ---------------------------------------------------------------------------
 * 3. Assertions
 * ------------------------------------------------------------------------- */

$failures = 0;
function check( $label, $condition, $detail = '' ) {
	global $failures;
	if ( $condition ) {
		echo "PASS  {$label}\n";
	} else {
		$failures++;
		echo "FAIL  {$label}" . ( $detail ? "  ({$detail})" : '' ) . "\n";
	}
}

// --- Fixture: two feed posts in two different categories -------------------
$guides = new WP_Term( 26, 'IPO Guides', 'ipo-guides' );
$market = new WP_Term( 23, 'Market Analysis', 'market-analysis' );
$uncat  = new WP_Term( 1, 'Uncategorized', 'uncategorized' );

$GLOBALS['ipob_test']['posts'] = array(
	(object) array( 'ID' => 101 ), // hero
	(object) array( 'ID' => 102 ), // feed post -> IPO Guides (+ Uncategorized)
	(object) array( 'ID' => 103 ), // feed post -> Market Analysis
);
$GLOBALS['ipob_test']['categories'] = array(
	101 => array( $market ),
	102 => array( $uncat, $guides ),
	103 => array( $market ),
);

$html = ipob_test_render_front_page();

$guides_link = '<a class="badge-teal" style="margin-bottom:8px;" href="https://ipobulletin.com/category/ipo-guides/">IPO Guides</a>';
$market_link = '<a class="badge-teal" style="margin-bottom:8px;" href="https://ipobulletin.com/category/market-analysis/">Market Analysis</a>';

check( 'feed card 1 shows IPO Guides badge linking to its archive', false !== strpos( $html, $guides_link ) );
check( 'feed card 2 shows Market Analysis badge linking to its archive', false !== strpos( $html, $market_link ) );
check(
	'no Uncategorized badge rendered',
	false === strpos( $html, '>Uncategorized<' ),
	'found Uncategorized in output'
);
check(
	'hard-coded "Market Analysis" span is gone',
	false === strpos( $html, '<span class="badge-teal" style="margin-bottom:8px;">Market Analysis</span>' )
);
check( 'hero badge still reads Top Market Story for a normal post', false !== strpos( $html, 'Top Market Story' ) );

// --- Hero post inside IPO Guides ------------------------------------------
$GLOBALS['ipob_test']['categories'][101] = array( $guides );
$html_guide = ipob_test_render_front_page();
check(
	'hero in IPO Guides shows the IPO Guides badge instead of Top Market Story',
	false !== strpos( $html_guide, '<a class="badge-teal" href="https://ipobulletin.com/category/ipo-guides/">IPO Guides</a>' )
		&& false === strpos( $html_guide, 'Top Market Story' )
);

// --- Empty search title ----------------------------------------------------
$sep = apply_filters_test( 'document_title_separator', '|' );
$GLOBALS['ipob_test']['is_search']  = true;
$GLOBALS['ipob_test']['search_q']   = '';
$parts = ipob_empty_search_title( array( 'title' => '', 'site' => 'IPO Bulletin' ) );
$title = trim( $parts['title'] . ' ' . $sep . ' IPO Bulletin' );
check( 'empty search title part becomes "Search IPO Bulletin"', 'Search IPO Bulletin' === $parts['title'] );
check( 'full empty-search document title is "Search IPO Bulletin | IPO Bulletin"', 'Search IPO Bulletin | IPO Bulletin' === $title, $title );

// A non-empty search must NOT be overwritten.
$GLOBALS['ipob_test']['search_q'] = 'tata capital';
$parts2 = ipob_empty_search_title( array( 'title' => 'Search results for &#8220;tata capital&#8221;' ) );
check(
	'non-empty search title is left untouched',
	'Search results for &#8220;tata capital&#8221;' === $parts2['title']
);

// A normal (non-search) page must not get the search title.
$GLOBALS['ipob_test']['is_search'] = false;
$parts3 = ipob_empty_search_title( array( 'title' => 'IPO GMP Today' ) );
check( 'non-search page title is left untouched', 'IPO GMP Today' === $parts3['title'] );

/**
 * Run a callback registered via add_filter() for a tag (test helper).
 */
function apply_filters_test( $tag, $value ) {
	foreach ( $GLOBALS['ipob_test']['filters'][ $tag ] ?? array() as $cb ) {
		$value = call_user_func( $cb, $value );
	}
	return $value;
}

/* ---------------------------------------------------------------------------
 * 3b. AIOSEO present/absent/mis-shaped (separate processes)
 * ------------------------------------------------------------------------- */

foreach ( array( 'aioseo_missing', 'aioseo_no_method', 'aioseo_ok', 'aioseo_throws' ) as $mode ) {
	$cmd    = escapeshellarg( PHP_BINARY ) . ' ' . escapeshellarg( __FILE__ ) . ' ' . escapeshellarg( $mode );
	$output = array();
	$code   = 0;
	exec( $cmd . ' 2>&1', $output, $code );
	$line = trim( implode( ' ', $output ) );
	check( "subprocess {$mode} exits 0 and falls back safely", 0 === $code, $line );
	echo '      ' . $line . "\n";
}

/* ------------------------------------------------------------------------- */

echo "\n" . ( 0 === $failures ? 'ALL TESTS PASSED' : $failures . ' TEST(S) FAILED' ) . "\n";
exit( 0 === $failures ? 0 : 1 );
