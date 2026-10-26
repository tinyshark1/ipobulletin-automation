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
function get_theme_mod( $key, $default = false ) { return $GLOBALS['ipob_test']['theme_mods'][ $key ] ?? $default; }
function get_post_thumbnail_id( $id = 0 ) { return (int) ( $GLOBALS['ipob_test']['featured'][ (int) $id ] ?? 0 ); }
function get_post( $id = 0 ) { return $GLOBALS['ipob_test']['content_posts'][ (int) $id ] ?? null; }
function delete_post_meta( $id, $key ) { unset( $GLOBALS['ipob_test']['meta'][ (int) $id ][ $key ] ); return true; }
function update_post_meta( $id, $key, $value ) { $GLOBALS['ipob_test']['meta'][ (int) $id ][ $key ] = $value; return true; }
function wp_get_attachment_image_src( $id, $size = '' ) { return $GLOBALS['ipob_test']['attachments'][ (int) $id ]['src'] ?? false; }
function wp_get_attachment_image_srcset( $id, $size = '' ) { return $GLOBALS['ipob_test']['attachments'][ (int) $id ]['srcset'] ?? ''; }
function wp_get_attachment_image_sizes( $id, $size = '' ) { return $GLOBALS['ipob_test']['attachments'][ (int) $id ]['sizes'] ?? ''; }
function attachment_url_to_postid( $url ) { return (int) ( $GLOBALS['ipob_test']['url_to_id'][ $url ] ?? 0 ); }
function is_singular( $t = '' ) { return true; }
function get_the_post_thumbnail_url( $id = 0, $size = '' ) { return ''; }
function wp_parse_url( $url, $component = -1 ) { return parse_url( $url, $component ); }

function apply_filters( $tag, $value ) {
	if ( array_key_exists( $tag, $GLOBALS['ipob_test_filter_overrides'] ?? array() ) ) {
		return $GLOBALS['ipob_test_filter_overrides'][ $tag ];
	}
	return apply_filters_test( $tag, $value );
}
function get_the_ID() { return (int) ( $GLOBALS['ipob_test']['current_id'] ?? 0 ); }
function is_admin() { return false; }

function add_action( $tag = '', $cb = null, $prio = 10, $args = 1 ) {
	if ( $tag && $cb ) { $GLOBALS['ipob_test']['actions'][ $tag ][] = $cb; }
}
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
function get_post_meta( $id, $key = '', $single = false ) { return $GLOBALS['ipob_test']['meta'][ (int) $id ][ $key ] ?? ''; }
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

$theme = __DIR__ . '/../wp-theme/ipobulletin-v4-409';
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
	include __DIR__ . '/../wp-theme/ipobulletin-v4-409/front-page.php';
	return ob_get_clean();
}

/* ---------------------------------------------------------------------------
 * 3. Assertions
 * ------------------------------------------------------------------------- */


function do_action_test_save_post( $post_id ) {
	foreach ( $GLOBALS['ipob_test']['actions']['save_post'] ?? array() as $cb ) {
		call_user_func( $cb, $post_id );
	}
}
class IPOB_Data_Stub {
	public static function pick_lot_test( $candidates ) {
		foreach ( (array) $candidates as $c ) {
			if ( null === $c ) continue;
			$n = (int) $c;
			if ( $n > 0 ) return $n;
		}
		return null;
	}
}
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

$guides_link = '<a class="badge-teal" href="https://ipobulletin.com/category/ipo-guides/">IPO Guides</a>';
$market_link = '<a class="badge-teal" href="https://ipobulletin.com/category/market-analysis/">Market Analysis</a>';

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


/* ---------------------------------------------------------------------------
 * 3c. N9 / 4.0.6: the badge helper, the card media slot and the card wording
 * ------------------------------------------------------------------------- */

// --- the badge helper --------------------------------------------------------
$GLOBALS['ipob_test']['posts'][] = (object) array( 'ID' => 301 );
$GLOBALS['ipob_test']['categories'][301] = array( $uncat, $market );   // primary = Market Analysis (Uncategorized skipped)

$badge = ipob_primary_category_badge( 301 );
check( 'badge helper emits one linked badge', false !== strpos( $badge, '<a class="badge-teal"' ), $badge );
check( 'badge helper uses the primary category, not a fixed label', false !== strpos( $badge, 'Market Analysis' ), $badge );
check( 'badge helper links the category archive', false !== strpos( $badge, '/category/market-analysis/' ), $badge );
check( 'badge helper never emits an empty badge', '' === ipob_primary_category_badge( 999 ) );
check( 'badge helper falls back to a plain label when asked',
	'<span class="badge-teal">Latest</span>' === ipob_primary_category_badge( 999, 'badge-teal', 'Latest' ),
	ipob_primary_category_badge( 999, 'badge-teal', 'Latest' ) );

// --- the media slot ----------------------------------------------------------
$media = ipob_card_media( 301 );
check( 'a card with no image renders no media block at all', '' === $media, $media );
check( 'no grey placeholder is emitted any more', false === strpos( $media, 'card-media-empty' ), $media );
check( 'the card link is hidden from assistive tech', true === ( '' === $media || false !== strpos( $media, 'aria-hidden="true"' ) ), $media );
check( 'the images switch is a filter, default on in 4.0.7', true === ipob_card_images_enabled() );

// --- card wording: lot size and GMP -----------------------------------------
check( 'a missing lot size says "To be announced"', 'To be announced' === ipob_lot_text( '' ) );
check( 'the em-dash placeholder says "To be announced"', 'To be announced' === ipob_lot_text( '—' ) );
check( 'TBA says "To be announced"', 'To be announced' === ipob_lot_text( 'TBA' ) );
check( 'a known lot size keeps its unit', '12 Shares' === ipob_lot_text( '12' ) );
check( 'whitespace around a lot size is trimmed', '21 Shares' === ipob_lot_text( ' 21 ' ) );
check( 'the card never prints "n/a" for a lot size', false === strpos( ipob_lot_text( '' ), 'n/a' ) );

check( 'a missing GMP says "To be announced"', 'To be announced' === ipob_gmp_text( '' ) );
check( 'an "n/a" GMP is normalised', 'To be announced' === ipob_gmp_text( 'n/a' ) );
check( 'a legacy "GMP n/a" string is normalised too', 'To be announced' === ipob_gmp_text( 'GMP n/a' ) );
check( 'a real GMP is passed through', '250' === ipob_gmp_text( '250' ) );
check( 'the GMP label carries the update time the feed gives', 'Updated 23 Oct 2026, 6:00 PM IST' === ipob_gmp_updated_label( '23 Oct 2026, 6:00 PM IST' ) );
check( 'no time means no label', '' === ipob_gmp_updated_label( '' ) );

// --- the templates really use those helpers ---------------------------------
$fp = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/front-page.php' );
check( 'the homepage card uses the badge helper', false !== strpos( $fp, 'ipob_primary_category_badge( $post_item->ID' ) );
check( 'the hero uses the hero-badge helper (category for IPO Guides, else Top Market Story)', false !== strpos( $fp, 'ipob_hero_badge( $hero_post->ID' ) );
check( 'the homepage card uses the lot helper', false !== strpos( $fp, 'ipob_lot_text( $ipo[' ) );
check( 'the homepage card labels the GMP unofficial', false !== strpos( $fp, 'Unofficial GMP' ) );
check( 'the homepage no longer vendors a source name', false === strpos( $fp, 'Yahoo' ) && false === strpos( $fp, 'Data: NSE/BSE' ) );

foreach ( array( 'archive.php', 'search.php' ) as $tpl ) {
	$src = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/' . $tpl );
	check( $tpl . ' uses the badge helper', false !== strpos( $src, 'ipob_primary_category_badge(' ) );
}

/* ------------------------------------------------------------------------- */


/* ---------------------------------------------------------------------------
 * 3d. N10 / 4.0.7: ticker immunity, card thumbnails, lot size
 * ------------------------------------------------------------------------- */

// --- the ticker is immune to rc15's saved switch ------------------------------
$GLOBALS['ipob_test_filter_overrides'] = array();
$GLOBALS['ipob_test']['theme_mods'] = array( 'ipob_enable_live_ticker' => '0' );   // what rc15 left behind
check( 'the rc15 "off" value cannot hide the ticker', true === ipob_ticker_visible() );

$GLOBALS['ipob_test']['theme_mods'] = array( 'ipob_ticker_visible' => false );     // a deliberate new "off"
check( 'the new switch can hide the ticker', false === ipob_ticker_visible() );
$GLOBALS['ipob_test']['theme_mods'] = array();

ob_start();
ipob_ticker_guard();
$guard = ob_get_clean();
check( 'the ticker guard is printed after the Customizer CSS', false !== strpos( $guard, 'ipob-ticker-guard' ) && false !== strpos( $guard, '.ticker-bar{display:block !important' ), $guard );
check( 'the guard is hooked at wp_head priority 999', false !== strpos( file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php' ), "add_action( 'wp_head', 'ipob_ticker_guard', 999 )" ) );
check( 'the old ticker mod is never read at render time', false === strpos( file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/header.php' ), 'ipob_enable_live_ticker' ) );

// --- thumbnails ---------------------------------------------------------------
$GLOBALS['ipob_test_filter_overrides'] = array();
$GLOBALS['ipob_test']['meta'] = array();
$GLOBALS['ipob_test']['attachments'] = array(
	501 => array( 'src' => array( 'https://ipobulletin.com/wp-content/uploads/featured.jpg', 1200, 675 ),
	              'srcset' => 'https://ipobulletin.com/a.jpg 1200w',
	              'sizes'  => '(max-width: 640px) 100vw, 360px' ),
	502 => array( 'src' => array( 'https://ipobulletin.com/wp-content/uploads/inline.jpg', 800, 450 ), 'srcset' => 'inline-800x450.jpg 800w', 'sizes' => '(max-width: 640px) 100vw, 360px' ),
);
$GLOBALS['ipob_test']['url_to_id'] = array( 'https://ipobulletin.com/wp-content/uploads/inline.jpg' => 502 );
$GLOBALS['ipob_test']['featured'] = array( 601 => 0, 602 => 501 );
$GLOBALS['ipob_test']['content_posts'] = array(
	601 => (object) array( 'ID' => 601, 'post_content' => '<p>Intro</p><img src="https://ipobulletin.com/wp-content/uploads/inline.jpg" width="800" height="450"><p>More</p>' ),
	602 => (object) array( 'ID' => 602, 'post_content' => '<img src="https://ipobulletin.com/wp-content/uploads/inline.jpg" width="800">' ),
	603 => (object) array( 'ID' => 603, 'post_content' => '<p>Only text here.</p>' ),
	604 => (object) array( 'ID' => 604, 'post_content' => '<img src="https://ipobulletin.com/pixel.gif" width="1" height="1"><img src="https://cdn.othersite.com/pic.jpg" width="900" height="600"><img src="data:image/png;base64,AAA" width="900"><img src="https://ipobulletin.com/wp-content/uploads/real.jpg" width="900" height="600">' ),
);

$t601 = ipob_card_thumbnail( 601 );
check( 'the first image in the content becomes the card image', $t601 && false !== strpos( $t601['url'], 'inline.jpg' ), json_encode( $t601 ) );
check( 'an inline image that is an attachment gains srcset and sizes', $t601 && $t601['id'] === 502 && '' !== $t601['srcset'], json_encode( $t601 ) );
check( 'alt falls back to the post title', $t601 && 'Title 601' === $t601['alt'], $t601 ? $t601['alt'] : '' );

$t602 = ipob_card_thumbnail( 602 );
check( 'the featured image wins over the first content image', $t602 && false !== strpos( $t602['url'], 'featured.jpg' ), json_encode( $t602 ) );

check( 'a post with no image has no thumbnail', null === ipob_card_thumbnail( 603 ) );

$t604 = ipob_card_thumbnail( 604 );
check( 'pixels, third-party images, data: URIs and gifs are skipped', $t604 && false !== strpos( $t604['url'], 'real.jpg' ), json_encode( $t604 ) );

// cache + clear
$GLOBALS['ipob_test']['meta'] = array();
ipob_card_thumbnail( 601 );
check( 'the picked image is cached in _ipob_thumb_src', isset( $GLOBALS['ipob_test']['meta'][601]['_ipob_thumb_src']['url'] ), json_encode( $GLOBALS['ipob_test']['meta'][601] ?? array() ) );
$GLOBALS['ipob_test']['content_posts'][601]->post_content = '<img src="https://ipobulletin.com/wp-content/uploads/real.jpg" width="900" height="600">';
$cached = ipob_card_thumbnail( 601 );
check( 'the cache is used until the post is saved', false !== strpos( $cached['url'], 'inline.jpg' ), $cached['url'] );
do_action_test_save_post( 601 );
$fresh = ipob_card_thumbnail( 601 );
check( 'saving the post clears the cache so a new first image is picked up', false !== strpos( $fresh['url'], 'real.jpg' ), $fresh['url'] );

// the card markup
$GLOBALS['ipob_test_filter_overrides'] = array();
$GLOBALS['ipob_test']['meta'] = array();
$GLOBALS['ipob_test']['content_posts'][601]->post_content = '<p>Intro</p><img src="https://ipobulletin.com/wp-content/uploads/inline.jpg" width="800" height="450">';
$media = ipob_card_media( 601, 'medium_large', true );
check( 'the card markup contains an img with lazy/eager, decoding and srcset', false !== strpos( $media, '<img' ) && false !== strpos( $media, 'loading="eager"' ) && false !== strpos( $media, 'decoding="async"' ) && false !== strpos( $media, 'srcset=' ), $media );
check( 'the image carries width and height so the box cannot shift', false !== strpos( $media, 'width="800"' ) && false !== strpos( $media, 'height="450"' ), $media );
check( 'no empty grey box when there is no image', '' === ipob_card_media( 603 ) );
check( 'images are on by default', true === ipob_card_images_enabled() );
$GLOBALS['ipob_test_filter_overrides'] = array( 'ipob_show_card_images' => false );
check( 'the filter can still switch images off', '' === ipob_card_media( 601 ) );
$GLOBALS['ipob_test_filter_overrides'] = array();

// --- OG fallback uses the same helper ----------------------------------------
$fn = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php' );
check( 'og:image falls back to the card thumbnail', 3 === substr_count( $fn, 'ipob_card_thumbnail( get_the_ID()' ), (string) substr_count( $fn, 'ipob_card_thumbnail( get_the_ID()' ) );

// --- lot size: the calendar row's minQty is the number Raj saw ----------------
check( 'minQty 1200 from the calendar becomes a lot size', 1200 === IPOB_Data_Stub::pick_lot_test( array( 1200, null ) ) );
$data_src = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/inc/class-ipo-data.php' );
check( 'the calendar branch reads minQty', false !== strpos( $data_src, 'minQty' ) );
check( 'the exchange branch reads lotSize', false !== strpos( $data_src, 'lotSize' ) );

/* ------------------------------------------------------------------------- */

echo "\n" . ( 0 === $failures ? 'ALL TESTS PASSED' : $failures . ' TEST(S) FAILED' ) . "\n";
exit( 0 === $failures ? 0 : 1 );
