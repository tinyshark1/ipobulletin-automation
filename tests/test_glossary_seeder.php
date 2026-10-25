<?php
/**
 * N22 Part 1.3 + 2.1 tests: glossary seeder idempotency and dedupe.
 *
 * Tests:
 *   1. Seeding 68 terms into an empty store gives 68 created, 0 skipped.
 *   2. Running the seeder again gives 0 created, 68 skipped (all >= 150 words).
 *   3. A short existing term (< 150 words) is updated, not skipped.
 *   4. Import twice gives exactly 68 posts (no duplicates).
 *   5. Pre-existing duplicates of a slug: dedupe trashes extras, keeps 1.
 *   6. An edited term is replaced and the post ID is unchanged.
 *   7. Each term has 150+ words in definition, 3+ FAQs, valid related slugs.
 *
 * Uses WordPress function stubs so no WordPress install or database is needed.
 *
 *     php tests/test_glossary_seeder.php
 */
error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ . '/' );
define( 'OBJECT', 'OBJECT' );

// ---- Global mock state ----
$G = array(
	'posts'         => array(),   // slug => (object) post
	'next_id'       => 1000,
	'metas'         => array(),   // post_id => key => value
	'trashed'       => array(),   // post_id => target_url
	'option_counts' => null,
	'pass'          => 0,
	'fail'          => 0,
);

// ---- WordPress function stubs ----
function get_page_by_path( $slug, $args = null, $post_type = '' ) {
	global $G;
	if ( isset( $G['posts'][ $slug ] ) ) {
		return $G['posts'][ $slug ];
	}
	return null;
}

function wp_insert_post( $args, $wp_error = false ) {
	global $G;
	$id    = $G['next_id']++;
	$slug  = $args['post_name'];
	$post  = (object) array(
		'ID'          => $id,
		'post_name'   => $slug,
		'post_title'  => $args['post_title'],
		'post_content'=> $args['post_content'],
		'post_date'   => '2024-01-01 00:00:00',
		'post_status' => $args['post_status'],
	);
	$G['posts'][ $slug ] = $post;
	$G['metas'][ $id ] = array();
	return $id;
}

function wp_update_post( $args, $wp_error = false ) {
	if ( isset( $args['ID'] ) ) {
		return $args['ID'];
	}
	return 0;
}

function wp_trash_post( $post_id ) {
	global $G;
	$G['trashed'][] = $post_id;
	foreach ( $G['posts'] as $slug => $p ) {
		if ( $p->ID === $post_id ) {
			$p->post_status = 'trash';
		}
	}
	return $post_id;
}

function update_post_meta( $post_id, $key, $value ) {
	global $G;
	if ( ! isset( $G['metas'][ $post_id ] ) ) {
		$G['metas'][ $post_id ] = array();
	}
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
	$slug = null;
	foreach ( $G['posts'] as $s => $p ) {
		if ( $p->ID === $post_id ) { $slug = $s; break; }
	}
	if ( $slug && $field === 'post_content' ) {
		return $G['posts'][ $slug ]->post_content;
	}
	return '';
}

function get_the_title( $post = null ) {
	if ( is_object( $post ) ) {
		return $post->post_title;
	}
	return 'Term';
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
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function wp_kses_post( $s ) { return $s; }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function wp_trim_words( $s, $n = 55 ) { return $s; }
function wp_json_encode( $d ) { return json_encode( $d ); }
function wp_verify_nonce( $n, $a ) { return true; }
function wp_create_nonce( $a ) { return 'nonce'; }
function wp_die( $m ) { echo "DIE: $m\n"; exit; }
function wp_safe_redirect( $u ) { return true; }
function wp_redirect( $u, $c = 302 ) { return true; }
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
function get_the_ID() { return 1; }
function the_post() { return null; }
function plugins_url( $path, $file ) { return 'http://example.com/' . $path; }
function wp_register_style() {}
function wp_enqueue_style() {}
function wp_register_script() {}
function wp_enqueue_script() {}
function wp_head() {}
function is_wp_error( $v ) { return false; }
function home_url( $p = '/' ) { return 'https://ipobulletin.com' . $p; }
function get_permalink( $post ) { if ( is_object( $post ) ) { return 'https://ipobulletin.com/glossary/' . $post->post_name . '/'; } return 'https://ipobulletin.com/'; }
class WP_Error { public function __construct() {} }
class WP_Post { public $ID; public $post_name; public $post_title; public $post_content; }

function get_posts( $args = array() ) {
	global $G;

	// Meta query: find by _ipob_term_slug
	$mk = $args['meta_key'] ?? '';
	$mv = $args['meta_value'] ?? '';
	if ( $mk && $mv ) {
		$result = array();
		foreach ( $G['posts'] as $slug => $p ) {
			if ( $p->post_status === 'trash' ) { continue; }
			if ( isset( $G['metas'][ $p->ID ][ $mk ] ) && $G['metas'][ $p->ID ][ $mk ] === $mv ) {
				$result[] = $p;
			}
		}
		return $result;
	}

	// Name query: find by post_name
	if ( isset( $args['name'] ) ) {
		$name   = $args['name'];
		$result = array();
		foreach ( $G['posts'] as $slug => $p ) {
			if ( $p->post_status === 'trash' ) { continue; }
			if ( $p->post_name === $name ) {
				$result[] = $p;
			}
		}
		return $result;
	}

	// No specific query: return all publish posts (for ipob_glossary_terms)
	$all = array();
	foreach ( $G['posts'] as $slug => $p ) {
		if ( $p->post_status !== 'publish' ) { continue; }
		$all[] = $p;
	}
	return $all;
}

function post_exists( $title, $status = 'publish', $post_type = '' ) {
	global $G;
	foreach ( $G['posts'] as $slug => $p ) {
		if ( $p->post_title === $title && $p->post_status === $status ) {
			return $p->ID;
		}
	}
	return 0;
}

function ok( $label, $cond, $detail = '' ) {
	global $G;
	if ( $cond ) { $G['pass']++; echo "PASS $label\n"; }
	else         { $G['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

// ---- Load the plugin ----
require_once __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php';

// ---- Load the terms data ----
$terms = json_decode( file_get_contents( IPOB_GLOSSARY_DATA ), true )['terms'];
assert( count( $terms ) === 68, "expected 68 terms, got " . count( $terms ) );

// ---- Test 1: Seed 68 terms into empty store ----
$counts = ipob_glossary_seed();
ok( 'seed creates 68 terms', $counts['created'] === 68, "got {$counts['created']}" );
ok( 'seed updates 0', $counts['updated'] === 0, "got {$counts['updated']}" );
ok( 'seed skips 0', $counts['skipped'] === 0, "got {$counts['skipped']}" );
ok( 'seed merged 0 (no dupes)', $counts['merged'] === 0, "got {$counts['merged']}" );
ok( 'seed trashed 0 (no dupes)', $counts['trashed'] === 0, "got {$counts['trashed']}" );
ok( '68 posts exist in store', count( $G['posts'] ) === 68, "got " . count( $G['posts'] ) );

// ---- Test 2: Run seeder again — idempotency ----
$counts2 = ipob_glossary_seed();
ok( 'second run creates 0', $counts2['created'] === 0, "got {$counts2['created']}" );
ok( 'second run skips 68', $counts2['skipped'] === 68, "got {$counts2['skipped']}" );

// ---- Test 3: Short existing term is updated ----
// post_exists() guards by title first, so to reach the update path
// we swap a term's post for one with a different title but same slug
// and a short definition (< 150 words).
$short_slug    = $terms[0]['slug'];
$short_new_id  = $G['next_id']++;
unset( $G['posts'][ $short_slug ] );
$G['posts'][ $short_slug ] = (object) array(
	'ID'          => $short_new_id,
	'post_name'   => $short_slug,
	'post_title'  => 'Old Title Variant',
	'post_content'=> '',
	'post_date'   => '2024-01-01 00:00:00',
	'post_status' => 'publish',
);
$G['metas'][ $short_new_id ] = array();
$G['metas'][ $short_new_id ]['_ipob_term_slug'] = $short_slug;
$G['metas'][ $short_new_id ]['_ipob_definition'] = 'Short.';
$counts3 = ipob_glossary_seed();
ok( 'short term is updated (not skipped)', $counts3['updated'] === 1, "got {$counts3['updated']}" );
ok( 'short term post ID unchanged', $G['posts'][ $short_slug ]->ID === $short_new_id, 'post ID changed' );

// ---- Test 4: Import twice gives exactly 68 posts (no duplicates) ----
ok( 'after double import post count is 68', count( $G['posts'] ) === 68, "got " . count( $G['posts'] ) );

// ---- Test 5: Pre-existing duplicates are deduped ----
$dup_slug = 'basis-of-allotment';
$orig_id  = $G['posts'][ $dup_slug ]->ID;
$dup1_id  = $G['next_id']++;
$dup1     = (object) array(
	'ID'          => $dup1_id,
	'post_name'   => 'basis-of-allotment-2',
	'post_title'  => 'Basis of allotment',
	'post_content'=> '',
	'post_date'   => '2024-01-02 00:00:00',
	'post_status' => 'publish',
);
$G['posts'][ 'basis-of-allotment-2' ] = $dup1;
$G['metas'][ $dup1_id ]['_ipob_term_slug'] = 'basis-of-allotment';
$G['metas'][ $dup1_id ]['_ipob_definition'] = 'Duplicate def.';

$dup2_id  = $G['next_id']++;
$dup2     = (object) array(
	'ID'          => $dup2_id,
	'post_name'   => 'basis-of-allotment-3',
	'post_title'  => 'Basis of allotment',
	'post_content'=> '',
	'post_date'   => '2024-01-03 00:00:00',
	'post_status' => 'publish',
);
$G['posts'][ 'basis-of-allotment-3' ] = $dup2;
$G['metas'][ $dup2_id ]['_ipob_term_slug'] = 'basis-of-allotment';
$G['metas'][ $dup2_id ]['_ipob_definition'] = 'Duplicate def 2.';

$counts_dedupe = ipob_glossary_dedupe();
ok( 'dedupe trashed 2 duplicates', $counts_dedupe['trashed'] === 2, "got {$counts_dedupe['trashed']}" );
ok( 'dedupe merged 2', $counts_dedupe['merged'] === 2, "got {$counts_dedupe['merged']}" );
ok( 'original post still exists', isset( $G['posts'][ $dup_slug ] ), 'original was trashed' );
ok( 'oldest kept (orig_id)', $G['posts'][ $dup_slug ]->ID === $orig_id, 'wrong post kept' );
$redirect1 = get_post_meta( $dup1_id, '_ipob_redirect_to', true );
$redirect2 = get_post_meta( $dup2_id, '_ipob_redirect_to', true );
ok( 'dup1 has redirect to kept post', ! empty( $redirect1 ), 'no redirect on dup1' );
ok( 'dup2 has redirect to kept post', ! empty( $redirect2 ), 'no redirect on dup2' );

// ---- Test 6: Term data quality ----
$all_defs_ok    = true;
$all_faqs_ok    = true;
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
ok( 'all 68 definitions >= 150 words', $all_defs_ok );
ok( 'all 68 terms have 3+ FAQs', $all_faqs_ok );
ok( 'all related slugs resolve to known terms', $all_related_ok );

// ---- Test 7: _ipob_term_slug is stored ----
ok( 'term has _ipob_term_slug meta', ! empty( $G['metas'][ $orig_id ]['_ipob_term_slug'] ), 'no _ipob_term_slug' );

// ---- Test 8: JSON data path ----
ok( 'data/glossary_terms.json exists', file_exists( IPOB_GLOSSARY_DATA ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $G['fail'] ? "FAILURES: {$G['fail']}" : "ALL TESTS PASSED" ) . " ({$G['pass']} assertions)\n";
exit( $G['fail'] ? 1 : 0 );
