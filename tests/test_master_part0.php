<?php
/**
 * MASTER Parts 0, 0b, 1, 2 tests: template precedence, the one resolver, the slug rule, the field-level merge and
 * the single status function.
 *
 *     php tests/test_master_part0.php
 */
error_reporting( E_ALL );
$GLOBALS['m'] = array( 'pass' => 0, 'fail' => 0, 'terms' => array(), 'options' => array(), 'meta' => array(), 'inserted' => 0 );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['m']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['m']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
define( 'IPOB_DATA_VERSION', '1.1.1' );
define( 'IPOB_DATA_TAXONOMY', 'ipob_ipo' );
define( 'IPOB_DATA_HUB_CPT', 'ipob_hub' );
define( 'IPOB_DATA_MANUAL_META', '_ipob_hub_manual' );

$GLOBALS['m']['terms'] = array(
	420 => array( 'term_id' => 420, 'name' => 'Core4 Engineers Limited', 'slug' => 'core4-engineers-sme-ipo', 'taxonomy' => 'ipob_ipo', 'count' => 2 ),
);
$GLOBALS['m']['meta'][420] = array( 'open_date' => '2026-10-23', 'close_date' => '2026-10-27' );

function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
function sanitize_textarea_field( $s ) { return sanitize_text_field( $s ); }
function esc_url_raw( $s ) { return (string) $s; }
function esc_url( $s ) { return (string) $s; }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function wp_json_encode( $v ) { return json_encode( $v ); }
$GLOBALS['m']['filters'] = array();
function add_action( $h, $cb, $p = 10 ) { $GLOBALS['m']['filters'][ $h ][ $p ][] = $cb; }
function add_filter( $h, $cb, $p = 10 ) { $GLOBALS['m']['filters'][ $h ][ $p ][] = $cb; }
function apply_filters( $h, $v ) {
	if ( empty( $GLOBALS['m']['filters'][ $h ] ) ) { return $v; }
	ksort( $GLOBALS['m']['filters'][ $h ] );
	foreach ( $GLOBALS['m']['filters'][ $h ] as $cbs ) { foreach ( $cbs as $cb ) { $v = $cb( $v ); } }
	return $v;
}
function do_action( $h ) { if ( empty( $GLOBALS['m']['filters'][ $h ] ) ) { return; } foreach ( $GLOBALS['m']['filters'][ $h ] as $cbs ) { foreach ( $cbs as $cb ) { $cb(); } } }
function register_rest_route() {} function register_post_type() {} function wp_schedule_event() {} function wp_next_scheduled() { return true; }
function wp_clear_scheduled_hook() {} function register_deactivation_hook() {}
function taxonomy_exists( $t ) { return 'ipob_ipo' === $t; }
function post_type_exists() { return false; }
function is_wp_error() { return false; }
function get_option( $k, $d = false ) { return $GLOBALS['m']['options'][ $k ] ?? $d; }
if ( ! function_exists( 'current_time' ) ) { function current_time( $t, $gmt = 0 ) { return $t === 'Y-m-d' ? date( 'Y-m-d' ) : ( $t === 'timestamp' ? time() : date( 'Y-m-d H:i:s' ) ); } }
function update_option( $k, $v, $autoload = null ) { $GLOBALS['m']['options'][ $k ] = $v; return true; }
function get_term_meta( $id, $k, $single = true ) { return $GLOBALS['m']['meta'][ $id ][ $k ] ?? ''; }
function update_term_meta( $id, $k, $v ) { $GLOBALS['m']['meta'][ $id ][ $k ] = $v; return true; }
function get_post_meta() { return ''; } function update_post_meta() { return true; }
function get_terms( $a = array() ) { return array_map( function ( $t ) { return (object) $t; }, array_values( $GLOBALS['m']['terms'] ) ); }
function get_term_by( $field, $value, $tax ) {
	foreach ( $GLOBALS['m']['terms'] as $t ) {
		if ( ( 'slug' === $field && $t['slug'] === $value ) || ( 'name' === $field && $t['name'] === $value ) || ( 'id' === $field && (int) $t['term_id'] === (int) $value ) ) {
			return (object) $t;
		}
	}
	return false;
}
function get_term( $id, $tax = '' ) { return isset( $GLOBALS['m']['terms'][ $id ] ) ? (object) $GLOBALS['m']['terms'][ $id ] : null; }
function get_term_link( $t, $tax = '' ) { return 'https://ipobulletin.com/ipo/' . ( is_object( $t ) ? $t['slug'] : $t ) . '/'; }
function wp_insert_term( $name, $tax, $args = array() ) {
	$id = 500 + ( ++$GLOBALS['m']['inserted'] );
	$GLOBALS['m']['terms'][ $id ] = array( 'term_id' => $id, 'name' => $name, 'slug' => $args['slug'], 'taxonomy' => $tax, 'count' => 0 );
	return array( 'term_id' => $id );
}
function get_page_by_path() { return null; }
function get_posts() { return array(); }
function wp_date( $f, $ts = null ) { return date( $f, $ts ?? time() ); }
function number_format_i18n( $n ) { return number_format( (float) $n ); }
function locate_template( $f ) { return file_exists( __DIR__ . '/../wp-theme/ipobulletin-v4-409/' . $f ) ? __DIR__ . '/../wp-theme/ipobulletin-v4-409/' . $f : ''; }
function is_tax( $t = '' ) { return (bool) ( $GLOBALS['m']['is_tax'] ?? false ); }
function is_singular() { return false; }
function is_404() { return false; }
function wp_safe_redirect() {}
function add_rewrite_rule() {} function flush_rewrite_rules() {}
function get_queried_object() { return null; }
function current_user_can() { return true; }
function get_the_terms() { return array(); }
function get_the_ID() { return 0; }
function wp_kses_post( $s ) { return $s; }
function wpautop( $s ) { return $p = '<p>' . $s . '</p>'; }

require_once __DIR__ . '/../wp-plugin/ipob-data/includes/hub-routes.php';
function get_template_directory() { return __DIR__ . '/../wp-theme/ipobulletin-v4-409'; }
function get_template_directory_uri() { return 'https://ipobulletin.com/wp-content/themes/ipobulletin-v4'; }
function get_stylesheet_directory_uri() { return get_template_directory_uri(); }
function wp_enqueue_style() {} function wp_enqueue_script() {} function wp_register_style() {} function wp_register_script() {}
function wp_localize_script() {} function wp_add_inline_style() {} function wp_add_inline_script() {}
function is_front_page() { return false; } function is_home() { return false; } function is_single() { return false; } function is_page() { return false; }
function is_archive() { return false; } function is_search() { return false; } function is_category() { return false; } function is_tag() { return false; }
function get_theme_mod( $k, $d = false ) { return $d; } function set_theme_mod() { return true; }
function get_bloginfo( $k = '' ) { return 'IPO Bulletin'; } function bloginfo( $k = '' ) { echo 'IPO Bulletin'; }
function esc_html__($s, $d = '') { return $s; } function __( $s, $d = '' ) { return $s; } function _e( $s, $d = '' ) { echo $s; }
function wp_body_open() {} function wp_head() {} function wp_footer() {} function body_class() {} function language_attributes() {}
function add_theme_support() {} function register_nav_menus() {} function has_nav_menu() { return false; } function wp_nav_menu() {}
function get_the_post_thumbnail() { return ''; } function has_post_thumbnail() { return false; }
function get_post( $id = 0 ) { return null; } function get_post_field() { return ''; } function get_the_excerpt() { return ''; }
function wp_trim_words() { return ''; } function wp_strip_all_tags( $s = '' ) { return $s; }
function home_url_ok() {}

// functions.php pulls in the whole data layer; take only the four pure helpers by brace matching
$theme_src = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php' );
foreach ( array( 'ipob_field_filled', 'ipob_merge_fields', 'ipob_issue_status', 'ipob_status_label' ) as $fn ) {
	$start = strpos( $theme_src, 'function ' . $fn . '(' );
	if ( false === $start ) { continue; }
	$brace = strpos( $theme_src, '{', $start );
	$depth = 0;
	for ( $i = $brace, $len = strlen( $theme_src ); $i < $len; $i++ ) {
		if ( '{' === $theme_src[ $i ] ) { $depth++; }
		elseif ( '}' === $theme_src[ $i ] ) { $depth--; if ( 0 === $depth ) { break; } }
	}
	eval( substr( $theme_src, $start, $i - $start + 1 ) );
}

// ------------------------------------------------ Part 0.1: template precedence
check( 'the hub template filter is registered at PHP_INT_MAX', false !== strpos( file_get_contents( __DIR__ . '/../wp-plugin/ipob-data/includes/hub-routes.php' ), 'PHP_INT_MAX' ) );
check( 'ipob-hubs steps aside when the theme ships the hub template', false !== strpos( file_get_contents( __DIR__ . '/../wp-plugin/ipob-hubs/includes/templates.php' ), "locate_template( 'taxonomy-ipob_ipo.php' )" ) );
$GLOBALS['m']['is_tax'] = true;
$tpl = apply_filters( 'template_include', '/wp-content/plugins/ipob-hubs/templates/page.php' );
check( 'the final template is the theme hub file, not the plugin page', '/taxonomy-ipob_ipo.php' === substr( (string) $tpl, -22 ) || false !== strpos( (string) $tpl, 'taxonomy-ipob_ipo.php' ), (string) $tpl );
check( 'the plugin still exposes its follow block for our template', function_exists( 'ipob_hubs_follow_block' ) || false !== strpos( file_get_contents( __DIR__ . '/../wp-plugin/ipob-hubs/includes/templates.php' ), 'function ipob_hubs_follow_block' ) );

// ------------------------------------------------ Part 1: the slug rule
check( 'a -sme-ipo legacy slug normalises to -ipo', 'core4-engineers-ipo' === ipob_data_normalise_ipo_slug( 'core4-engineers-sme-ipo' ) );
check( '-nse / -bse / -ltd are stripped', 'acme-universal-ipo' === ipob_data_normalise_ipo_slug( 'acme-universal-nse-ltd' ) );
check( 'a trailing exchange id is stripped', 'ravita-engineering-ipo' === ipob_data_normalise_ipo_slug( 'ravita-engineering-1234567-ipo' ) );
check( 'a name alone produces a slug', 'ajwa-projects-ipo' === ipob_data_normalise_ipo_slug( '', 'Ajwa Projects' ) );

// ------------------------------------------------ Part 0.2: the resolver
$id = ipob_data_ensure_hub( 'Core4 Engineers Limited', 'core4-engineers' );
check( 'Core4 resolves to the existing term', 420 === $id, (string) $id );
$aliases = get_option( 'ipob_hub_aliases', array() );
check( 'the legacy slug is aliased so it 301s to the canonical one', isset( $aliases['core4-engineers-sme-ipo'] ) && 'core4-engineers-ipo' === $aliases['core4-engineers-sme-ipo'], json_encode( $aliases ) );
$id2 = ipob_data_ensure_hub( 'Ajwa Projects', '' );
check( 'a company with no hub gets one created', $id2 > 0 && 'ajwa-projects-ipo' === $GLOBALS['m']['terms'][ $id2 ]['slug'], (string) $id2 );
check( 'the same company does not get a second hub', $id2 === ipob_data_ensure_hub( 'Ajwa Projects', '' ) );

// ------------------------------------------------ Part 0b: field-level merge
$fields = array( 'open_date', 'close_date', 'allotment_date', 'listing_date', 'lot_size', 'issue_size', 'gmp', 'gmp_updated' );
$base   = array( 'name' => 'Core4 Engineers Limited', 'open_date' => '2026-10-23', 'close_date' => '2026-10-27',
	'allotment_date' => '2026-10-28', 'listing_date' => '2026-10-30', 'lot_size' => 1200, 'issue_size' => '54.82' );
$gmp    = array( 'name' => 'Core4 Engineers Limited', 'open_date' => '', 'close_date' => '', 'lot_size' => 0, 'gmp' => 0, 'gmp_updated' => '24 Oct, 12:00 PM' );
$merged = ipob_merge_fields( $base, $gmp, $fields );
check( 'an empty gmp-row date does not erase the filled open date', '2026-10-23' === $merged['open_date'], (string) $merged['open_date'] );
check( 'the close date survives', '2026-10-27' === $merged['close_date'] );
check( 'lot size 0 does not erase 1200', 1200 === (int) $merged['lot_size'] );
check( 'a GMP of 0 with a fresh timestamp is kept as a quote', isset( $merged['gmp'] ) && '0' === (string) $merged['gmp'] && '24 Oct, 12:00 PM' === $merged['gmp_updated'] );

$only_close = ipob_merge_fields( array( 'name' => 'X' ), array( 'close_date' => '2026-10-27', 'open_date' => '' ), array( 'open_date', 'close_date' ) );
check( 'with only one source holding a close date, opens stays empty and closes shows', '' === (string) ( $only_close['open_date'] ?? '' ) && '2026-10-27' === $only_close['close_date'] );
check( 'empty/falsey helpers agree on "not filled"', false === ipob_field_filled( '' ) && false === ipob_field_filled( '0' ) && false === ipob_field_filled( 0 ) && true === ipob_field_filled( '1200' ) );

// ------------------------------------------------ Part 2: one status truth
$st = 'ipob_issue_status';
check( 'opens in the future is Upcoming', 'Upcoming' === $st( array( 'open_date' => gmdate( 'Y-m-d', time() + 86400 * 3 ), 'close_date' => gmdate( 'Y-m-d', time() + 86400 * 5 ) ) ) );
check( 'today inside the window is Open', 'Open' === $st( array( 'open_date' => gmdate( 'Y-m-d', time() - 86400 ), 'close_date' => gmdate( 'Y-m-d', time() + 86400 ) ) ) );
check( 'closed 5 days ago is Recently closed', 'Recently closed' === $st( array( 'open_date' => gmdate( 'Y-m-d', time() - 86400 * 20 ), 'close_date' => gmdate( 'Y-m-d', time() - 86400 * 5 ) ) ) );
check( 'closed 90 days ago is Closed', 'Closed' === $st( array( 'close_date' => gmdate( 'Y-m-d', time() - 86400 * 90 ) ) ) );
check( 'allotment date passed is Allotment out', 'Allotment out' === $st( array( 'close_date' => gmdate( 'Y-m-d', time() - 86400 * 3 ), 'allotment_date' => gmdate( 'Y-m-d', time() - 86400 ) ) ) );
check( 'listed yesterday is Recently listed', 'Recently listed' === $st( array( 'listing_date' => gmdate( 'Y-m-d', time() - 86400 ) ) ) );
check( 'listed a year ago is Listed', 'Listed' === $st( array( 'listing_date' => gmdate( 'Y-m-d', time() - 86400 * 365 ) ) ) );
check( 'the pill wording comes from the same function', 'Open' === ipob_status_label( array( 'open_date' => gmdate( 'Y-m-d', time() - 86400 ), 'close_date' => gmdate( 'Y-m-d', time() + 86400 ) ) ) );

// ------------------------------------------------ Part 2: no list-page links for IPOs
$theme = realpath( __DIR__ . '/../wp-theme/ipobulletin-v4-409' );
$bad   = array();
foreach ( glob( $theme . '/*.php' ) as $file ) {
	$src = file_get_contents( $file );
	if ( preg_match( '/ipo-hub-link[^>]*href="[^"]*open-ipos/', $src ) ) {
		$bad[] = basename( $file );
	}
}
check( 'no template hard-codes a list page inside an IPO link', empty( $bad ), implode( ',', $bad ) );
check( 'the helper is the only place that builds the link', 1 === substr_count( file_get_contents( $theme . '/functions.php' ), 'function ipob_hub_link_html' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['m']['fail'] ? 'FAILURES: ' . $GLOBALS['m']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['m']['pass'] . " assertions)\n";
exit( $GLOBALS['m']['fail'] ? 1 : 0 );
