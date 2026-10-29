<?php
/**
 * N33 Test Suite: Glossary Auto-linking & Filtering Rules
 * Verifies:
 * - First occurrence only per term per post
 * - Skip inside headings (h1-h6), links (a), buttons (button), code/pre
 * - Skip on term's own page
 * - Max 10 links per post cap
 * - Whole-word case-insensitive match
 * - Acronyms and parenthetical titles match (GMP, ASBA, RHP, DRHP)
 * - Real permalinks (/glossary/<slug>/)
 *
 * Run with: php tests/php/test_n33_glossary.php
 */
error_reporting( E_ALL );
$GLOBALS['g'] = array( 'pass' => 0, 'fail' => 0 );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) {
		$GLOBALS['g']['pass']++;
		echo "PASS $label\n";
	} else {
		$GLOBALS['g']['fail']++;
		echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n";
	}
}

if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ );
}

function add_action() {}
function add_filter() {}
function add_rewrite_rule() {}
function register_post_type() {}
function register_activation_hook() {}
function register_deactivation_hook() {}
function wp_register_style() {}
function wp_register_script() {}
function wp_enqueue_style() {}
function wp_enqueue_script() {}
function wp_add_inline_script() {}
function is_admin() { return false; }
function is_feed() { return false; }
function esc_url( $s ) { return $s; }
function esc_url_raw( $s ) { return $s; }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function get_the_title( $p = null ) { return is_object( $p ) ? $p->post_title : 'Term'; }
function get_permalink( $p = null ) {
	$slug = is_object( $p ) ? $p->post_name : 'term';
	return 'https://ipobulletin.com/glossary/' . $slug . '/';
}
function get_post_meta( $id, $k, $single = true ) { return ''; }

// Mock is_singular and get_post
$GLOBALS['current_singular'] = null;
function is_singular( $cpt = '' ) {
	return $GLOBALS['current_singular'] !== null;
}
function get_post() {
	return $GLOBALS['current_singular'];
}

function get_posts( $args = array() ) {
	static $posts = null;
	if ( $posts !== null ) return $posts;
	$json = json_decode( file_get_contents( __DIR__ . '/../../wp-plugin/ipob-glossary/data/glossary_terms.json' ), true );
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

require_once __DIR__ . '/../../wp-plugin/ipob-glossary/ipob-glossary.php';

echo "=== N33 Glossary Auto-Link Rule Tests ===\n";

// 1. First occurrence only linked
$html1 = '<p>The lot size is 1200.</p><p>Remember the lot size cannot be broken.</p>';
$out1 = ipob_glossary_autolink( $html1 );
check( 'Only first occurrence of term is linked', substr_count( $out1, 'class="ipob-term"' ) === 1 );
check( 'First occurrence has lot-size term link', false !== strpos( $out1, 'data-term="lot-size"' ) );
check( 'Second occurrence remains plain text', false !== strpos( $out1, 'Remember the lot size cannot be broken' ) );

// 2. Acronyms with parenthetical titles match (e.g. GMP, ASBA, RHP)
$html2 = '<p>The GMP signal is strong.</p><p>Apply using ASBA.</p><p>Read the RHP details carefully.</p>';
$out2 = ipob_glossary_autolink( $html2 );
check( 'GMP acronym is linked', false !== strpos( $out2, 'data-term="gmp"' ) );
check( 'ASBA acronym is linked', false !== strpos( $out2, 'data-term="asba"' ) );
check( 'RHP acronym is linked', false !== strpos( $out2, 'data-term="rhp"' ) );

// 3. Skip inside headings (h1, h2, h3, h4, h5, h6)
$html3 = '<h2>What is Lot Size and GMP?</h2><p>Here we explain lot size and GMP in detail.</p>';
$out3 = ipob_glossary_autolink( $html3 );
check( 'Headings are never linked', false === strpos( substr( $out3, 0, strpos( $out3, '</h2>' ) ), 'class="ipob-term"' ) );
check( 'Body text after heading is linked', false !== strpos( substr( $out3, strpos( $out3, '</h2>' ) ), 'data-term="lot-size"' ) );

// 4. Skip inside existing links
$html4 = '<p>Read our <a href="https://example.com/lot">existing lot size guide</a> here.</p><p>Later, lot size is mentioned again.</p>';
$out4 = ipob_glossary_autolink( $html4 );
check( 'Term inside existing anchor is not linked', false === strpos( substr( $out4, 0, strpos( $out4, '</a>' ) ), 'class="ipob-term"' ) );
check( 'Term after existing anchor is linked', false !== strpos( substr( $out4, strpos( $out4, '</a>' ) ), 'data-term="lot-size"' ) );

// 5. Skip inside buttons
$html5 = '<p><button type="button">Check GMP Now</button></p><p>The GMP is unofficial.</p>';
$out5 = ipob_glossary_autolink( $html5 );
check( 'Term inside button is not linked', false === strpos( substr( $out5, 0, strpos( $out5, '</button>' ) ), 'class="ipob-term"' ) );
check( 'Term outside button is linked', false !== strpos( substr( $out5, strpos( $out5, '</button>' ) ), 'data-term="gmp"' ) );

// 6. Skip inside code and pre
$html6 = '<p>Run <code>get_gmp()</code> to check lot size.</p><pre>lot size = 50;</pre><p>Normal lot size text.</p>';
$out6 = ipob_glossary_autolink( $html6 );
check( 'Term inside code is not linked', false === strpos( substr( $out6, 0, strpos( $out6, '</code>' ) ), 'class="ipob-term"' ) );
check( 'Term inside pre is not linked', false === strpos( substr( $out6, strpos( $out6, '<pre>' ), strpos( $out6, '</pre>' ) ), 'class="ipob-term"' ) );
check( 'Term in regular paragraph is linked', false !== strpos( substr( $out6, strpos( $out6, '</pre>' ) ), 'data-term="lot-size"' ) );

// 7. Skip on term's own page
$GLOBALS['current_singular'] = (object) array( 'post_name' => 'lot-size' );
$html7 = '<p>On this page about lot size, lot size is explained.</p><p>GMP is another concept.</p>';
$out7 = ipob_glossary_autolink( $html7 );
check( 'Term on its own page is not linked to itself', false === strpos( $out7, 'data-term="lot-size"' ) );
check( 'Other terms on the page are still linked', false !== strpos( $out7, 'data-term="gmp"' ) );
$GLOBALS['current_singular'] = null;

// 8. Max 10 links per post cap
$many_terms = '';
$term_list = array( 'GMP', 'lot size', 'ASBA', 'RHP', 'DRHP', 'price band', 'allotment', 'face value', 'issue size', 'SME IPO', 'market maker', 'anchor investor', 'QIB', 'HNI' );
foreach ( $term_list as $t ) {
	$many_terms .= '<p>We discuss ' . $t . ' in this section.</p>';
}
$out8 = ipob_glossary_autolink( $many_terms );
$total_links = substr_count( $out8, 'class="ipob-term"' );
check( 'Total auto-links capped at exactly at most 10 per post', $total_links === 10, "Got $total_links links" );

// 9. Whole word matching case-insensitive
$html9 = '<p>Check the lot sizes, allotments, and GMPs.</p><p>The normal lot size applies.</p><p>Final allotment follows.</p>';
$out9 = ipob_glossary_autolink( $html9 );
check( 'Plural/derivative "lot sizes" not linked', false === strpos( $out9, 'href="https://ipobulletin.com/glossary/lot-size/">lot sizes</a>' ) );
check( 'Exact whole-word "lot size" is linked', false !== strpos( $out9, 'href="https://ipobulletin.com/glossary/lot-size/" data-term="lot-size" data-kind="term">lot size</a>' ) );

// 10. Real URL format verification
check( 'Generated URLs follow canonical /glossary/<slug>/ pattern', false !== strpos( $out9, 'href="https://ipobulletin.com/glossary/lot-size/"' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['g']['fail'] ? 'FAILURES: ' . $GLOBALS['g']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['g']['pass'] . " assertions)\n";
exit( $GLOBALS['g']['fail'] ? 1 : 0 );
