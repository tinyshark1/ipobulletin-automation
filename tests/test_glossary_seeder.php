<?php
/**
 * N20 Part 2 tests: glossary seeder idempotency.
 *
 * Tests:
 *   1. Seeding 51 terms into an empty store gives 51 created, 0 skipped.
 *   2. Running the seeder again gives 0 created, 51 skipped (all >= 150 words).
 *   3. A short existing term (< 150 words) is updated, not skipped.
 *   4. Each term has 150+ words in definition, 3+ FAQs, valid related slugs.
 *
 * Uses WordPress function stubs so no WordPress install or database is needed.
 *
 *   php tests/test_glossary_seeder.php
 */
error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ . '/' );

// ---- Global mock state ----
$G = array(
	'posts'       => array(),   // slug => post_id (simulating get_page_by_path)
	'next_id'     => 1000,
	'metas'       => array(),   // post_id => key => value
	'option_counts' => null,
	'created'     => 0,
	'updated'     => 0,
	'skipped'     => 0,
);

// ---- WordPress function stubs ----
function get_page_by_path( $slug, $args = null ) {
	global $G;
	if ( isset( $G['posts'][ $slug ] ) ) {
		return (object) array( 'ID' => $G['posts'][ $slug ], 'post_name' => $slug, 'post_title' => $slug );
	}
	return null;
}

function wp_insert_post( $args, $wp_error = false ) {
	global $G;
	$id = $G['next_id']++;
	$slug = $args['post_name'];
	$G['posts'][ $slug ] = $id;
	$G['metas'][ $id ] = array();
	return $id;
}

function wp_update_post( $args, $wp_error = false ) {
	return $args['ID'];
}

function update_post_meta( $post_id, $key, $value ) {
	global $G;
	$G['metas'][ $post_id ][ $key ] = $value;
}

function get_post_meta( $post_id, $key, $single = true ) {
	global $G;
	if ( ! isset( $G['metas'][ $post_id ][ $key ] ) ) {
		return $single ? '' : array();
	}
	$v = $G['metas'][ $post_id ][ $key ];
	return $single ? $v : $v;
}

function get_post_field( $field, $post_id ) {
	global $G;
	return '';
}

function get_the_title( $post = null ) {
	$slug = $post->post_name;
	return $slug;
}

function update_option( $key, $value, $autoload = false ) {
	global $G;
	$G['option_counts'] = $value;
}

function get_option( $key, $default = false ) {
	global $G;
	return $G['option_counts'] ?? $default;
}

function current_user_can( $cap ) { return true; }
function is_singular( $t ) { return false; }
function is_admin() { return false; }
function is_feed() { return false; }
function get_query_var( $k ) { return false; }
function locate_template( $f ) { return ''; }
function is_post_type_archive( $t ) { return false; }
function admin_url( $p = '' ) { return 'http://example.com/wp-admin/' . $p; }
function esc_url( $s ) { return $s; }
function esc_attr( $s ) { return htmlspecialchars( (string) $s ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s ); }
function wp_kses_post( $s ) { return $s; }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function wp_trim_words( $s, $n = 55 ) { return $s; }
function wp_json_encode( $d ) { return json_encode( $d ); }
function wp_verify_nonce( $n, $a ) { return true; }
function wp_create_nonce( $a ) { return 'nonce'; }
function wp_die( $m ) { echo "DIE: $m\n"; exit; }
function wp_safe_redirect( $u ) { return true; }
function add_query_arg( $k, $v, $u ) { return $u . '?' . $k . '=' . $v; }
function wp_validate_redirect( $u, $d ) { return $u ?: $d; }
function wp_unslash( $s ) { return $s; }
function add_action() {}
function add_filter() {}
function register_activation_hook() {}
function register_post_type() {}
function remove_action() {}
function remove_filter() {}
function wp_deregister_script() {}
function wp_deregister_style() {}
function get_posts( $args = array() ) { return array(); }
function get_the_ID() { return 1; }
function the_post() { return null; }
function plugins_url( $path, $file ) { return 'http://example.com/' . $path; }
function wp_register_style() {}
function wp_enqueue_style() {}
function wp_register_script() {}
function wp_enqueue_script() {}
function wp_head() {}
function is_wp_error( $v ) { return false; }
class WP_Error { public function __construct() {} }
class WP_Post { public $ID; public $post_name; public $post_title; public $post_content; }

// ---- Load the plugin ----
require_once __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php';

// ---- Load the terms data ----
$terms = json_decode( file_get_contents( IPOB_GLOSSARY_DATA ), true )['terms'];
assert( count( $terms ) === 51 );

$G['pass'] = 0;
$G['fail'] = 0;
function ok( $label, $cond, $detail = '' ) {
	global $G;
	if ( $cond ) { $G['pass']++; echo "PASS $label\n"; }
	else { $G['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

// ---- Test 1: Seed 51 terms into empty store ----
$counts = ipob_glossary_seed();
ok( 'seed creates 51 terms', $counts['created'] === 51, "got {$counts['created']}" );
ok( 'seed updates 0', $counts['updated'] === 0, "got {$counts['updated']}" );
ok( 'seed skips 0', $counts['skipped'] === 0, "got {$counts['skipped']}" );
ok( '51 posts exist in store', count( $G['posts'] ) === 51, "got " . count( $G['posts'] ) );

// ---- Test 2: Run seeder again — idempotency ----
$counts2 = ipob_glossary_seed();
ok( 'second run creates 0', $counts2['created'] === 0, "got {$counts2['created']}" );
ok( 'second run skips 51', $counts2['skipped'] === 51, "got {$counts2['skipped']}" );

// ---- Test 3: Short existing term is updated ----
// Find a slug, manually set its content to a short value, then re-seed
$short_slug = $terms[0]['slug'];
$short_id   = $G['posts'][ $short_slug ];
$G['metas'][ $short_id ]['_ipob_definition'] = 'Short.';  // < 150 words
$counts3 = ipob_glossary_seed();
ok( 'short term is updated (not skipped)', $counts3['updated'] === 1, "got {$counts3['updated']}" );

// ---- Test 4: Term data quality ----
$all_defs_ok = true;
$all_faqs_ok = true;
$all_related_ok = true;
$slugs = array_column( $terms, 'slug' );
foreach ( $terms as $t ) {
	$wc = str_word_count( strip_tags( (string) $t['definition'] ) );
	if ( $wc < 150 ) $all_defs_ok = false;
	if ( count( $t['faq'] ?? array() ) < 3 ) $all_faqs_ok = false;
	foreach ( ($t['related'] ?? array()) as $rel ) {
		if ( ! in_array( $rel, $slugs ) ) $all_related_ok = false;
	}
}
ok( 'all 51 definitions >= 150 words', $all_defs_ok );
ok( 'all 51 terms have 3+ FAQs', $all_faqs_ok );
ok( 'all related slugs resolve to known terms', $all_related_ok );

// ---- Test 5: JSON is inside the data path ----
ok( 'data/glossary_terms.json exists', file_exists( IPOB_GLOSSARY_DATA ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $G['fail'] ? "FAILURES: {$G['fail']}" : "ALL TESTS PASSED" ) . " ({$G['pass']} assertions)\n";
exit( $G['fail'] ? 1 : 0 );
