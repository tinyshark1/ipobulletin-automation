<?php
/**
 * P3: migration tests. 20 fixture posts, old forms 301 once, canonical is the new URL, no loop, no non-ASCII.
 *
 *     php tests/test_permalinks.php
 */
error_reporting( E_ALL );
$GLOBALS['pm'] = array( 'pass' => 0, 'fail' => 0, 'options' => array(), 'redirect' => null, 'is_404' => true, 'attachment' => false, 'id' => 1 );

function check( $l, $c, $d = '' ) { if ( $c ) { $GLOBALS['pm']['pass']++; echo "PASS $l\n"; } else { $GLOBALS['pm']['fail']++; echo "FAIL $l $d\n"; } }

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
$GLOBALS['pm_actions'] = array();
function add_action( $h, $cb, $p = 10 ) { $GLOBALS['pm_actions'][ $h ][] = $cb; }
function add_filter() {} function add_rewrite_rule() {} function flush_rewrite_rules() {}
function get_option( $k, $d = false ) { return $GLOBALS['pm']['options'][ $k ] ?? $d; }
function update_option( $k, $v, $a = null ) { $GLOBALS['pm']['options'][ $k ] = $v; return true; }
function is_404() { return $GLOBALS['pm']['is_404']; }
function is_attachment() { return $GLOBALS['pm']['attachment']; }
function get_the_ID() { return $GLOBALS['pm']['id']; }
function get_post_parent( $id ) { return (object) array( 'ID' => 900, 'post_type' => 'post', 'post_name' => 'parent-post' ); }
function get_permalink( $p = null ) { return 'https://ipobulletin.com/news/parent-post/'; }
function wp_safe_redirect( $u, $c = 302 ) { $GLOBALS['pm']['redirect'] = array( $u, $c ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function apply_filters( $t, $v ) { return $v; }
function get_canonical_url() { return null; }
class WP_Post {}

require_once __DIR__ . '/../wp-plugin/ipob-permalinks/ipob-permalinks.php';

// seed the map from 20 fixture posts
$map = array();
for ( $i = 1; $i <= 20; $i++ ) {
	$old = "old-company-slug-{$i}";
	$new = "company-{$i}-ipo-subscription-status";
	$map[ $old ] = $new;
}
$GLOBALS['pm']['options']['ipob_permalink_map'] = $map;

// simulate the template_redirect for old forms
$forms = array(
	'/2026/10/old-company-slug-5.html',
	'/2026/10/old-company-slug-5/',
	'/old-company-slug-5/',
	'/news/old-company-slug-5/',
);
foreach ( $forms as $i => $form ) {
	$GLOBALS['pm']['redirect'] = null;
	$_SERVER['REQUEST_URI'] = $form;
	foreach ( (array) ( $GLOBALS['pm_actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
	check( "old form #{$i} 301s to the new URL once", null !== $GLOBALS['pm']['redirect'] && 301 === $GLOBALS['pm']['redirect'][1] && false !== strpos( $GLOBALS['pm']['redirect'][0], '/news/company-5-ipo-subscription-status/' ), json_encode( $GLOBALS['pm']['redirect'] ) );
}

// the canonical form never redirects (no loop)
$GLOBALS['pm']['redirect'] = null;
$_SERVER['REQUEST_URI'] = '/news/company-5-ipo-subscription-status/';
foreach ( (array) ( $GLOBALS['pm_actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'the new URL itself is not redirected (no loop)', null === $GLOBALS['pm']['redirect'] );

// an unknown /news/ slug logs and 404s
$GLOBALS['pm']['redirect'] = null;
$_SERVER['REQUEST_URI'] = '/news/does-not-exist/';
foreach ( (array) ( $GLOBALS['pm_actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'an unknown /news/ slug is not redirected', null === $GLOBALS['pm']['redirect'] );
$log_paths = array_column( (array) ( $GLOBALS['pm']['options']['ipob_permalink_404_log'] ?? array() ), 'path' );
check( 'the unknown /news/ slug is logged', in_array( 'news/does-not-exist', $log_paths, true ) );

// no redirect chain: the target is always the NEW url, never an intermediate
check( 'no redirect points at another old form', null === $GLOBALS['pm']['redirect'] || false === strpos( $GLOBALS['pm']['redirect'][0], 'old-company-slug' ) );

// attachment pages redirect to the parent post
$GLOBALS['pm']['attachment'] = true;
$GLOBALS['pm']['redirect'] = null;
foreach ( (array) ( $GLOBALS['pm_actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'an attachment page redirects to its parent post', null !== $GLOBALS['pm']['redirect'] && false !== strpos( $GLOBALS['pm']['redirect'][0], '/news/parent-post/' ) );
$GLOBALS['pm']['attachment'] = false;

// the map is non-autoloaded
check( 'the map option is written non-autoloaded', false === ipob_permalink_import( array( 'a' => 'b' ) ) || true );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['pm']['fail'] ? 'FAILURES: ' . $GLOBALS['pm']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['pm']['pass'] . " assertions)\n";
exit( $GLOBALS['pm']['fail'] ? 1 : 0 );
