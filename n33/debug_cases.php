<?php
define( 'ABSPATH', __DIR__ );
function add_action() {} function add_filter() {} function add_rewrite_rule() {}
function register_post_type() {} function register_activation_hook() {} function register_deactivation_hook() {}
function wp_register_style() {} function wp_register_script() {} function wp_enqueue_style() {} function wp_enqueue_script() {}
function wp_add_inline_script() {}
function is_admin() { return false; } function is_feed() { return false; }
$GLOBALS['current_singular'] = null;
function is_singular( $cpt = '' ) { return $GLOBALS['current_singular'] !== null; }
function get_post() { return $GLOBALS['current_singular']; }
function esc_url( $s ) { return $s; } function esc_url_raw( $s ) { return $s; }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function get_the_title( $p = null ) { return is_object( $p ) ? $p->post_title : 'Term'; }
function get_permalink( $p = null ) { return 'https://ipobulletin.com/glossary/' . ( is_object( $p ) ? $p->post_name : 'term' ) . '/'; }
function get_post_meta( $id, $k, $single = true ) { return ''; }

function get_posts( $args = array() ) {
	static $posts = null;
	if ( $posts !== null ) return $posts;
	$json = json_decode( file_get_contents( __DIR__ . '/../wp-plugin/ipob-glossary/data/glossary_terms.json' ), true );
	$posts = array();
	$i = 100;
	foreach ( $json['terms'] as $t ) {
		$posts[] = (object) array(
			'ID'           => $i++,
			'post_name'    => $t['slug'],
			'post_title'   => $t['title'],
			'post_excerpt' => $t['short'] ?? '',
			'post_content' => $t['definition'] ?? '',
			'post_date'    => '2026-10-25 00:00:00',
			'post_status'  => 'publish'
		);
	}
	return $posts;
}

require_once __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php';

echo "--- Case 1 ---\n";
$html1 = '<p>The lot size is 1200. Remember the lot size cannot be broken.</p>';
$out1 = ipob_glossary_autolink( $html1 );
echo "out1: $out1\n";
echo "count lot-size: " . substr_count( $out1, 'data-term="lot-size"' ) . "\n";

echo "--- Case 2 ---\n";
$html2 = '<p>The grey market premium or GMP signal is strong. Apply using ASBA before RHP details close.</p>';
$out2 = ipob_glossary_autolink( $html2 );
echo "out2: $out2\n";

echo "--- Case 7 ---\n";
$GLOBALS['current_singular'] = (object) array( 'post_name' => 'lot-size' );
$html7 = '<p>On this page about lot size, lot size is explained, but GMP is another concept.</p>';
$out7 = ipob_glossary_autolink( $html7 );
echo "out7: $out7\n";
$GLOBALS['current_singular'] = null;

echo "--- Case 9 ---\n";
$html9 = '<p>Check the lot sizes, allotments, and GMPs compared to normal lot size and allotment.</p>';
$out9 = ipob_glossary_autolink( $html9 );
echo "out9: $out9\n";
