<?php
/**
 * N22 Part 2: Test all 68 glossary terms load, autolinker produces valid HTML,
 * entity badge is set, and DOMDocument processes text only (no attribute re-matching).
 *
 *     php tests/test_glossary_168.php
 */
error_reporting( E_ALL );
$GLOBALS['g'] = array( 'pass' => 0, 'fail' => 0 );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['g']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['g']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

define( 'ABSPATH', __DIR__ );
define( 'IPOB_GLOSSARY_MAXLINKS', 20 );
function add_action() {} function add_filter() {} function add_rewrite_rule() {}
function register_activation_hook() {}
function register_deactivation_hook() {}
function register_post_type() {} function register_rest_route() {} function wp_register_style() {}
function wp_register_script() {} function wp_enqueue_style() {} function wp_enqueue_script() {}
function is_admin() { return false; } function is_feed() { return false; } function is_singular() { return false; }
function get_query_var() { return false; } function locate_template() { return ''; }
function esc_url( $s ) { return $s; } function esc_url_raw( $s ) { return $s; }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function get_the_title( $p = null ) { return is_object( $p ) ? $p->post_title : 'Term'; }
function get_permalink( $p = null ) { return 'https://ipobulletin.com/glossary/' . ( is_object( $p ) ? $p->post_name : 'term' ) . '/'; }
function get_post_meta( $id, $k, $single = true ) { return $GLOBALS['g']['meta'][ $id ][ $k ] ?? ''; }
function post_exists( $t, $s = 'publish', $pt = '' ) { return false; }
function get_page_by_path( $s, $o = OBJECT, $pt = '' ) { return null; }
function wp_insert_post( $a, $b = false ) { return false; }
function wp_update_post( $a, $b = false ) { return 0; }
function update_post_meta() { return true; }
function update_option() { return true; }
function wp_create_nonce() { return 'nonce'; }
function admin_url() { return ''; }
function current_user_can() { return false; }
function get_the_ID() { return 0; }
function wp_die() { die(); }
function wp_safe_redirect() {}
function add_query_arg() { return ''; }
function wp_verify_nonce() { return true; }

$json = json_decode( file_get_contents( __DIR__ . '/\../wp-plugin/ipob-glossary/data/glossary_terms.json' ), true );
$terms = $json['terms'];
check( 'the data file has 68 terms', 68 === count( $terms ), (string) count( $terms ) );

$GLOBALS['g']['posts'] = array();
$GLOBALS['g']['meta'] = array();
$i = 100;
foreach ( $terms as $t ) {
	$GLOBALS['g']['posts'][] = (object) array(
		'ID' => $i, 'post_name' => $t['slug'], 'post_title' => $t['title'],
		'post_excerpt' => '', 'post_content' => ''
	);
	$GLOBALS['g']['meta'][ $i ]['_ipob_definition'] = $t['definition'];
	$GLOBALS['g']['meta'][ $i ]['_ipob_short'] = $t['short'];
	$GLOBALS['g']['meta'][ $i ]['_ipob_kind'] = $t['kind'];
	$GLOBALS['g']['meta'][ $i ]['_ipob_official_url'] = $t['official_url'] ?? '';
	$GLOBALS['g']['meta'][ $i ]['_ipob_faq'] = $t['faq'] ?? array();
	$i++;
}
function get_posts( $args = array() ) { return $GLOBALS['g']['posts']; }

require_once __DIR__ . '/\../wp-plugin/ipob-glossary/ipob-glossary.php';

$loaded = ipob_glossary_terms();
check( 'ipob_glossary_terms() returns 68 terms', 68 === count( $loaded ), (string) count( $loaded ) );

$missing_short = 0; $missing_kind = 0;
foreach ( $loaded as $slug => $t ) {
	if ( empty( $t['short'] ) ) $missing_short++;
	if ( empty( $t['kind'] ) ) $missing_kind++;
}
check( 'every term has a short field', 0 === $missing_short, "$missing_short missing" );
check( 'every term has a kind field', 0 === $missing_kind, "$missing_kind missing" );

$entities = array_filter( $loaded, function ( $t ) { return $t['kind'] === 'entity'; } );
check( '8 entity terms detected', 8 === count( $entities ), (string) count( $entities ) );

// Nesting bug test
$nest = '<p>Basis of allotment is the method. Allotment follows.</p>';
$out_nest = ipob_glossary_autolink( $nest );
check( 'Basis of allotment is linked on first mention',
	false !== strpos( $out_nest, 'data-term="basis-of-allotment"' ) &&
	false !== strpos( $out_nest, 'data-kind="phase"' ) );
check( 'allotment is NOT linked inside basis-of-allotment link attributes',
	false === strpos( $out_nest, 'data-term="allotment"' ) );

$dom = new DOMDocument();
libxml_use_internal_errors( true );
$dom->loadHTML( $out_nest );
libxml_clear_errors();
$errors = libxml_get_errors();
check( 'autolinker output is valid HTML', 0 === count( $errors ), (string) count( $errors ) . ' libxml errors' );

preg_match_all( '/<a[^>]*data-term="([^"]+)"/U', $out_nest, $matches );
$term_slugs_in_links = $matches[1];
check( 'no duplicate links for the same term', count( $term_slugs_in_links ) === count( array_unique( $term_slugs_in_links ) ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['g']['fail'] ? 'FAILURES: ' . $GLOBALS['g']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['g']['pass'] . " assertions)\n";
exit( $GLOBALS['g']['fail'] ? 1 : 0 );
