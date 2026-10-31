<?php
define( 'ABSPATH', __DIR__ . '/' );
/**
 * Unit tests for ipob-permalinks 2.1.0.
 */

// Minimal WordPress function mocks
$GLOBALS['options'] = array();
$GLOBALS['filters'] = array();
$GLOBALS['actions'] = array();
$GLOBALS['rewrites'] = array();

function get_option( $name, $default = false ) {
    return $GLOBALS['options'][ $name ] ?? $default;
}

function update_option( $name, $value, $autoload = null ) {
    $GLOBALS['options'][ $name ] = $value;
    return true;
}

function add_option( $name, $value, $deprecated = '', $autoload = 'yes' ) {
    if ( ! isset( $GLOBALS['options'][ $name ] ) ) {
        $GLOBALS['options'][ $name ] = $value;
        return true;
    }
    return false;
}

function home_url( $path = '' ) {
    return 'https://ipobulletin.com' . ( 0 === strpos( $path, '/' ) ? $path : '/' . $path );
}

function add_rewrite_tag( $tag, $regex ) {
    $GLOBALS['rewrites']['tags'][ $tag ] = $regex;
}

function add_rewrite_rule( $regex, $query, $after = 'bottom' ) {
    $GLOBALS['rewrites']['rules'][] = array( 'regex' => $regex, 'query' => $query, 'after' => $after );
}

function add_filter( $hook, $callback, $priority = 10, $accepted_args = 1 ) {
    $GLOBALS['filters'][ $hook ][] = $callback;
}

function add_action( $hook, $callback, $priority = 10, $accepted_args = 1 ) {
    $GLOBALS['actions'][ $hook ][] = $callback;
}

function register_activation_hook( $file, $callback ) {}
function register_deactivation_hook( $file, $callback ) {}
function flush_rewrite_rules( $hard = true ) {}
function plugin_dir_path( $file ) { return __DIR__ . '/../wp-plugin/ipob-permalinks/'; }
function is_admin() { return false; }
function wp_doing_ajax() { return false; }
function wp_doing_cron() { return false; }
function is_attachment() { return false; }
function is_singular( $type = null ) { return true; }

class WP_Post_Mock {
    public $ID;
    public $post_type = 'post';
    public $post_name = 'test-post';
    public $post_title = 'Test Post';
    public function __construct( $id, $name = 'test-post', $title = 'Test Post' ) {
        $this->ID = $id;
        $this->post_name = $name;
        $this->post_title = $title;
    }
}

$GLOBALS['queried_object'] = new WP_Post_Mock( 100, 'karamtara-engineering-ipo-allotment-out' );
function get_queried_object() { return $GLOBALS['queried_object']; }
function get_post( $post ) {
    if ( is_object( $post ) ) return $post;
    return new WP_Post_Mock( (int) $post );
}

// Load plugin
require_once __DIR__ . '/../wp-plugin/ipob-permalinks/ipob-permalinks.php';

$passes = 0;
$fails = 0;

function ok( $msg, $cond ) {
    global $passes, $fails;
    if ( $cond ) {
        echo "PASS  $msg\n";
        $passes++;
    } else {
        echo "FAIL  $msg\n";
        $fails++;
    }
}

echo "=== Running ipob-permalinks 2.1.0 Unit Tests ===\n";

// 1. Initial State: mode off
ok( "default mode is 'off'", get_option( 'ipob_permalinks_mode', 'off' ) === 'off' );
ok( "in mode 'off', post is not in scope", false === ipob_permalinks_post_in_scope( 100 ) );

// 2. Setup mock maps
$rev = array( 'ipo/karamtara-engineering/allotment-status' => 100 );
$fwd = array( 100 => 'ipo/karamtara-engineering/allotment-status' );
update_option( 'ipob_permalink_reverse_map', $rev );
update_option( 'ipob_permalink_forward_map', $fwd );

// 3. Test resolve mode
update_option( 'ipob_permalinks_mode', 'resolve' );
ok( "in mode 'resolve', post is not in scope for redirection", false === ipob_permalinks_post_in_scope( 100 ) );

// Test parse_request
class WP_Request_Mock {
    public $query_vars = array();
}
$wp = new WP_Request_Mock();
$wp->query_vars['ipob_permalink_path'] = 'ipo/karamtara-engineering/allotment-status/';
ipob_permalinks_parse_request( $wp );
ok( "parse_request sets p=100 from reverse map", ( $wp->query_vars['p'] ?? 0 ) === 100 );
ok( "parse_request unsets ipob_permalink_path", ! isset( $wp->query_vars['ipob_permalink_path'] ) );

// Test unmapped path in parse_request
$wp_unmapped = new WP_Request_Mock();
$wp_unmapped->query_vars['ipob_permalink_path'] = 'ipo/hgs-india-ipo';
ipob_permalinks_parse_request( $wp_unmapped );
ok( "unmapped path leaves query_vars untouched (hub safe)", ( $wp_unmapped->query_vars['ipob_permalink_path'] ?? '' ) === 'ipo/hgs-india-ipo' );

// 4. Test pilot mode
update_option( 'ipob_permalinks_mode', 'pilot' );
update_option( 'ipob_permalinks_pilot_ids', array( 100 ) );
ok( "in pilot mode, post in pilot list is in scope", true === ipob_permalinks_post_in_scope( 100 ) );
ok( "in pilot mode, post NOT in pilot list is NOT in scope", false === ipob_permalinks_post_in_scope( 200 ) );

// Test post_link in pilot mode
$old_url = 'https://ipobulletin.com/2026/09/karamtara-engineering.html';
$new_url = ipob_permalinks_filter_link( $old_url, 100 );
ok( "post_link returns new URL for post in scope", $new_url === 'https://ipobulletin.com/ipo/karamtara-engineering/allotment-status/' );
$unscoped_url = ipob_permalinks_filter_link( $old_url, 200 );
ok( "post_link returns old URL for post not in pilot", $unscoped_url === $old_url );

// 5. Test live mode
update_option( 'ipob_permalinks_mode', 'live' );
ok( "in live mode, any post is in scope", true === ipob_permalinks_post_in_scope( 200 ) );

// 6. Test rewrites registered
ipob_permalinks_register_rewrites();
ok( "rewrites include ^ipo/(.+?)/?$", any_rewrite( '^ipo/(.+?)/?$' ) );
ok( "rewrites include ^stocks/(.+?)/?$", any_rewrite( '^stocks/(.+?)/?$' ) );
ok( "rewrites include ^index/(.+?)/?$", any_rewrite( '^index/(.+?)/?$' ) );
ok( "rewrites include ^guides/(.+?)/?$", any_rewrite( '^guides/(.+?)/?$' ) );
ok( "rewrites include ^news/(.+?)/?$", any_rewrite( '^news/(.+?)/?$' ) );

function any_rewrite( $pattern ) {
    foreach ( $GLOBALS['rewrites']['rules'] as $rule ) {
        if ( $rule['regex'] === $pattern ) return true;
    }
    return false;
}

echo "\nSummary: $passes passed, $fails failed.\n";
if ( $fails > 0 ) exit( 1 );
