<?php
/**
 * A3: permalink plugin v2.0.0 tests - 25+ assertions.
 *   php tests/test_permalinks.php
 */
error_reporting( E_ALL );

$GLOBALS['pm'] = array(
    'pass'        => 0,
    'fail'        => 0,
    'options'     => array(),
    'redirect'    => null,
    'is_404'      => true,
    'attachment'  => false,
    'id'          => 1,
    'post'        => null,
);
$GLOBALS['pm_actions'] = array();
$GLOBALS['pm_filters'] = array();

function check( $l, $c, $d = '' ) {
    if ( $c ) { $GLOBALS['pm']['pass']++; echo "PASS $l\n"; }
    else { $GLOBALS['pm']['fail']++; echo "FAIL $l $d\n"; }
}

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
function add_action( $h, $cb, $p = 10 ) { $GLOBALS['pm_actions'][ $h ][] = $cb; }
function add_filter( $h, $cb, $p = 10, $a = 1 ) {
    if ( ! isset( $GLOBALS['pm_filters'][ $h ] ) ) $GLOBALS['pm_filters'][ $h ] = array();
    $GLOBALS['pm_filters'][ $h ][] = $cb;
}
function add_rewrite_rule() {}
function flush_rewrite_rules() {}
function get_option( $k, $d = false ) { return $GLOBALS['pm']['options'][ $k ] ?? $d; }
function update_option( $k, $v, $a = null ) { $GLOBALS['pm']['options'][ $k ] = $v; return true; }
function is_404() { return $GLOBALS['pm']['is_404']; }
function is_attachment() { return $GLOBALS['pm']['attachment']; }
function is_singular() { return ! $GLOBALS['pm']['is_404'] && null !== $GLOBALS['pm']['post']; }
function get_the_ID() { return $GLOBALS['pm']['id']; }
function get_post_parent( $id ) { return (object) array( 'ID' => 900, 'post_type' => 'post', 'post_name' => 'parent-post' ); }
function get_permalink( $p = null ) {
    if ( is_object( $p ) ) return home_url( '/' . $p->post_name . '/' );
    return 'https://ipobulletin.com/news/parent-post/';
}
function get_post() { return $GLOBALS['pm']['post']; }
function wp_safe_redirect( $u, $c = 302 ) { $GLOBALS['pm']['redirect'] = array( $u, $c ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function apply_filters( $t, ...$args ) {
    $v = $args[0] ?? null;
    if ( isset( $GLOBALS['pm_filters'][ $t ] ) ) {
        foreach ( $GLOBALS['pm_filters'][ $t ] as $cb ) { $v = call_user_func( $cb, ...$args ); }
    }
    return $v;
}
class WP_Post {
    public $ID; public $post_type; public $post_name;
    function __construct( $id = 0 ) { $this->ID = $id; $this->post_type = 'post'; $this->post_name = 'test-post'; }
}

require_once __DIR__ . '/../wp-plugin/ipob-permalinks/ipob-permalinks.php';

// Seed redirect map (old_slug => new_path)
$redirect_map = array(
    'hd-fire-protect-ipo-15-subsc' => 'https://ipobulletin.com/ipo/hd-fire-protect-ipo/gmp/',
    'bonfiglioli-transmissions-ip' => 'https://ipobulletin.com/ipo/bonfiglioli-transmissions-ipo/gmp/',
    'old-slug-a'                  => 'https://ipobulletin.com/ipo/company-x-ipo/gmp/',
    'old-slug-b'                  => 'https://ipobulletin.com/ipo/company-x-ipo/gmp-2/',
);
// Seed post URL map (post_id => new_url)
$post_url_map = array(
    101 => 'https://ipobulletin.com/ipo/hd-fire-protect-ipo/gmp/',
    102 => 'https://ipobulletin.com/ipo/bonfiglioli-transmissions-ipo/gmp/',
    103 => 'https://ipobulletin.com/ipo/company-x-ipo/gmp/',
    104 => 'https://ipobulletin.com/ipo/company-x-ipo/gmp-2/',
    201 => 'https://ipobulletin.com/stocks/welcorp/welspun-corp-230-ytd-surge/',
);
ipob_permalink_import( $redirect_map, $post_url_map );

function run_redirect( $uri ) {
    $GLOBALS['pm']['redirect'] = null;
    $GLOBALS['pm']['is_404'] = true;
    $_SERVER['REQUEST_URI'] = $uri;
    foreach ( (array) ( $GLOBALS['pm_actions']['template_redirect'] ?? array() ) as $cb ) { call_user_func( $cb ); }
}

/* TEST 1-4: Old URL forms -> 301 to new URL */
$old_forms = array(
    '/2026/10/hd-fire-protect-ipo-15-subsc.html',
    '/2026/10/hd-fire-protect-ipo-15-subsc/',
    '/hd-fire-protect-ipo-15-subsc/',
    '/news/hd-fire-protect-ipo-15-subsc/',
);
$expected = 'https://ipobulletin.com/ipo/hd-fire-protect-ipo/gmp/';
foreach ( $old_forms as $i => $form ) {
    run_redirect( $form );
    $ok = null !== $GLOBALS['pm']['redirect'] && 301 === $GLOBALS['pm']['redirect'][1] && 0 === strpos( $GLOBALS['pm']['redirect'][0], $expected );
    check( "old form #{$i} 301 to new URL", $ok );
}

/* TEST 5: New URL does NOT redirect (no loop) */
run_redirect( '/ipo/hd-fire-protect-ipo/gmp/' );
check( 'new URL not redirected (no loop)', null === $GLOBALS['pm']['redirect'] );

/* TEST 6: Unknown /news/ slug -> 404 + logged */
run_redirect( '/news/does-not-exist/' );
check( 'unknown /news/ not redirected', null === $GLOBALS['pm']['redirect'] );
$log = array_column( (array) ( $GLOBALS['pm']['options']['ipob_permalink_404_log_v2'] ?? array() ), 'path' );
check( 'unknown /news/ logged in 404 log', in_array( 'news/does-not-exist', $log, true ) );

/* TEST 7: Unknown non-news URL -> 404 */
run_redirect( '/totally-unknown/' );
check( 'unknown non-news stays 404', null === $GLOBALS['pm']['redirect'] );

/* TEST 8: Loop guard - self-ref suppressed */
$GLOBALS['pm']['options']['ipob_permalink_map_v2']['self-ref'] = 'https://ipobulletin.com/news/self-ref/';
run_redirect( '/news/self-ref/' );
check( 'self-ref redirect suppressed (loop guard)', null === $GLOBALS['pm']['redirect'] );
unset( $GLOBALS['pm']['options']['ipob_permalink_map_v2']['self-ref'] );

/* TEST 9: Unmapped old slug -> no redirect */
run_redirect( '/unmapped-old-slug/' );
check( 'unmapped old slug no redirect', null === $GLOBALS['pm']['redirect'] );

/* TEST 10-11: Collision -2 suffix */
run_redirect( '/old-slug-a/' );
check( 'collision first -> /gmp/', null !== $GLOBALS['pm']['redirect'] && 'https://ipobulletin.com/ipo/company-x-ipo/gmp/' === $GLOBALS['pm']['redirect'][0] );
run_redirect( '/old-slug-b/' );
check( 'collision second -> /gmp-2/', null !== $GLOBALS['pm']['redirect'] && 'https://ipobulletin.com/ipo/company-x-ipo/gmp-2/' === $GLOBALS['pm']['redirect'][0] );

/* TEST 12: Attachment -> parent new URL */
$GLOBALS['pm']['attachment'] = true;
$GLOBALS['pm']['redirect'] = null;
$GLOBALS['pm']['id'] = 505;
foreach ( (array) ( $GLOBALS['pm_actions']['template_redirect'] ?? array() ) as $cb ) { call_user_func( $cb ); }
check( 'attachment redirects to parent new URL 301', null !== $GLOBALS['pm']['redirect'] && 301 === $GLOBALS['pm']['redirect'][1] );
$GLOBALS['pm']['attachment'] = false;

/* TEST 13-14: Maps stored */
check( 'redirect map stored', is_array( get_option( 'ipob_permalink_map_v2' ) ) );
check( 'post URL map stored', isset( get_option( 'ipob_post_url_map_v2' )[101] ) );

/* TEST 15-17: post_link filter */
$linked = apply_filters( 'post_link', 'https://ipobulletin.com/?p=101', 101 );
check( 'post_link IPO 101 returns new URL', $linked === 'https://ipobulletin.com/ipo/hd-fire-protect-ipo/gmp/' );
$linked2 = apply_filters( 'post_link', 'https://ipobulletin.com/?p=201', 201 );
check( 'post_link stock 201 returns new URL', $linked2 === 'https://ipobulletin.com/stocks/welcorp/welspun-corp-230-ytd-surge/' );
$linked3 = apply_filters( 'post_link', 'https://ipobulletin.com/?p=99999', 99999 );
check( 'post_link unknown falls through', $linked3 === 'https://ipobulletin.com/?p=99999' );

/* TEST 18: Canonical returns new form */
$wp_p = new WP_Post( 101 );
$canon = apply_filters( 'get_canonical_url', 'https://ipobulletin.com/?p=101', $wp_p );
check( 'canonical returns new URL', $canon === 'https://ipobulletin.com/ipo/hd-fire-protect-ipo/gmp/' );

/* TEST 19-21: BreadcrumbList JSON-LD */
$GLOBALS['pm']['is_404'] = false;
$GLOBALS['pm']['post'] = new WP_Post( 101 );
$_SERVER['REQUEST_URI'] = '/ipo/hd-fire-protect-ipo/gmp/';
$bc = ipob_permalink_breadcrumbs( '' );
check( 'breadcrumbs has BreadcrumbList', false !== strpos( $bc, 'BreadcrumbList' ) );
check( 'breadcrumbs has Home', false !== strpos( $bc, 'Home' ) );
check( 'breadcrumbs has segment name', false !== strpos( $bc, 'Hd Fire Protect Ipo' ) );
$GLOBALS['pm']['is_404'] = true;
$GLOBALS['pm']['post'] = null;

/* TEST 22-23: Rewrite rules registered */
check( 'init action registered rewrite rules', count( (array) ( $GLOBALS['pm_actions']['init'] ?? array() ) ) >= 1 );
foreach ( (array) ( $GLOBALS['pm_actions']['init'] ?? array() ) as $cb ) { call_user_func( $cb ); }
check( 'rewrite rules version set to 2.0.0', get_option( 'ipob_permalink_rules_version' ) === '2.0.0' );

/* TEST 24: Date-based .html form 301 */
run_redirect( '/2026/10/bonfiglioli-transmissions-ip.html' );
check( 'date-based .html 301 to new URL', null !== $GLOBALS['pm']['redirect'] && 301 === $GLOBALS['pm']['redirect'][1] && 0 === strpos( $GLOBALS['pm']['redirect'][0], 'https://ipobulletin.com/ipo/bonfiglioli-transmissions-ipo/gmp/' ) );

/* TEST 25: Multiple old forms -> one new URL */
$target = 'https://ipobulletin.com/ipo/bonfiglioli-transmissions-ipo/gmp/';
$all_hit = true;
foreach ( array( '/2026/10/bonfiglioli-transmissions-ip/', '/bonfiglioli-transmissions-ip/' ) as $form ) {
    run_redirect( $form );
    if ( null === $GLOBALS['pm']['redirect'] || 0 !== strpos( $GLOBALS['pm']['redirect'][0], $target ) ) { $all_hit = false; }
}
check( 'multiple old forms map to one canonical URL', $all_hit );

/* TEST 26: Import stores maps */
$ok = ipob_permalink_import( array( 'k' => 'v' ), array( 999 => 'https://x.com/' ) );
check( 'import returns true', true === $ok );
check( 'import stored redirect map key', isset( get_option( 'ipob_permalink_map_v2' )['k'] ) );
check( 'import stored post URL map key', isset( get_option( 'ipob_post_url_map_v2' )[999] ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo( $GLOBALS['pm']['fail'] ? 'FAILURES: ' . $GLOBALS['pm']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['pm']['pass'] . " assertions)\n";
exit( $GLOBALS['pm']['fail'] ? 1 : 0 );
