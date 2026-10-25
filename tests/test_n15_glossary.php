<?php
/**
 * N15 Part C tests (updated for N22 DOMDocument rewrite v1.1.0):
 * first mention only, cap of 20, never inside headings/links/table headers,
 * data-term wiring, and the inline short-text data (no extra request).
 *
 *     php tests/test_n15_glossary.php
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

$GLOBALS['g']['posts'] = array();
foreach ( array(
	array( 1, 'cut-off-price',   'Cut-off price' ),
	array( 2, 'lot-size',        'Lot size' ),
	array( 3, 'gmp',             'GMP' ),
	array( 4, 'allotment',       'Allotment' ),
	array( 5, 'basis-of-allotment', 'Basis of allotment' ),
) as $row ) {
	$GLOBALS['g']['posts'][] = (object) array( 'ID' => $row[0], 'post_name' => $row[1], 'post_title' => $row[2],
		'post_excerpt' => 'A short definition of ' . $row[2] . '.', 'post_content' => '' );
	$GLOBALS['g']['meta'][ $row[0] ]['_ipob_definition'] = 'Definition of ' . $row[2] . ' in our own words.';
	$GLOBALS['g']['meta'][ $row[0] ]['_ipob_short'] = 'Short text for ' . $row[2];
	$GLOBALS['g']['meta'][ $row[0] ]['_ipob_kind'] = 'term';
}
// Override basis-of-allotment kind
$GLOBALS['g']['meta'][ 5 ]['_ipob_kind'] = 'phase';
function get_posts( $args = array() ) { return $GLOBALS['g']['posts']; }

require_once __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php';

// 1. First mention only, data-term wiring
$html = '<p>The cut-off price matters, and the cut-off price is final.</p><p>Lot size decides your cheque.</p>';
$out  = ipob_glossary_autolink( $html );
check( 'the first mention becomes a link', 1 === preg_match_all( '/<a[^>]*class="ipob-term"[^>]*data-term="cut-off-price"/', $out ), (string) preg_match_all( '/<a[^>]*class="ipob-term"[^>]*data-term="cut-off-price"/', $out ) );
check( 'the second mention of the same term is left alone', 1 === preg_match_all( '/<a[^>]*class="ipob-term"[^>]*data-term="cut-off-price"/', $out ), (string) preg_match_all( '/<a[^>]*class="ipob-term"[^>]*data-term="cut-off-price"/', $out ) );
check( 'another term on the same page is linked too', false !== strpos( $out, 'data-term="lot-size"' ) );
check( 'the link points at the glossary page', false !== strpos( $out, 'https://ipobulletin.com/glossary/cut-off-price/' ) );
check( 'short text + kind ride along hidden, so no request is needed', false !== strpos( $out, 'class="ipob-terms-data" hidden' ) );
check( 'the link carries data-kind for the JS badge', false !== strpos( $out, 'data-kind="term"' ) );

// 2. Heading is never linked
$heading = '<h2>Lot size and cut-off price</h2><p>Your lot size matters.</p>';
$h       = ipob_glossary_autolink( $heading );
check( 'a heading is never linked', false === strpos( substr( $h, 0, strpos( $h, '</h2>' ) ), 'ipob-term' ) );
check( 'the body after the heading still links', false !== strpos( $h, 'data-term="lot-size"' ) );

// 3. Text inside an existing link is not re-linked
$link = '<p><a href="https://example.com">Cut-off price explained elsewhere</a></p><p>Cut-off price again.</p>';
$l    = ipob_glossary_autolink( $link );
check( 'text inside an existing link is not re-linked', 0 === substr_count( substr( $l, 0, strpos( $l, '</a>' ) + 4 ), 'ipob-term' ) );
check( 'the later plain mention is linked', false !== strpos( $l, 'data-term="cut-off-price"' ) );

// 4. Table header is not linked
$table = '<table><tr><th>Lot size</th></tr><tr><td>Lot size is 1,200 shares.</td></tr></table>';
$t     = ipob_glossary_autolink( $table );
check( 'a table header cell is not linked', 0 === substr_count( substr( $t, 0, strpos( $t, '</th>' ) ), 'ipob-term' ) );
check( 'the table body is linked', false !== strpos( $t, 'data-term="lot-size"' ) );

// 5. Cap of 20
$many = '';
for ( $i = 0; $i < 40; $i++ ) {
	$many .= '<p>Para ' . $i . ': the cut-off price, the lot size, the GMP, the allotment.</p>';
}
$capped = ipob_glossary_autolink( $many );
check( 'the cap keeps links at or below 20', substr_count( $capped, 'class="ipob-term"' ) <= 20, (string) substr_count( $capped, 'class="ipob-term"' ) );
check( 'the cap still publishes short-data for what it linked', false !== strpos( $capped, 'data-term="allotment"' ) );

// 6. Short words are not linked inside longer words
$word = '<p>Lot sizes and allotments are words, not the terms.</p>';
$w    = ipob_glossary_autolink( $word );
check( 'a term is not linked inside a longer word', false === strpos( $w, 'data-term="lot-size"' ) );
check( 'empty content is untouched', '' === ipob_glossary_autolink( '' ) );

// 7. The nesting bug: "Basis of allotment" linked, "allotment" must NOT match inside link attributes
$nest = '<p>Basis of allotment is final. Allotment follows.</p>';
$out_nest = ipob_glossary_autolink( $nest );
check( 'Basis of allotment is linked on first mention', false !== strpos( $out_nest, 'data-term="basis-of-allotment"' ) );
check( 'allotment is NOT linked inside basis-of-allotment attributes', false === strpos( $out_nest, 'data-term="allotment"' ) );

// 8. JS budget and a11y wiring
$js = file_get_contents( __DIR__ . '/../wp-plugin/ipob-glossary/assets/glossary.js' );
check( 'the hover card script is under 5 KB', strlen( $js ) < 5120, strlen( $js ) . ' B' );
check( 'Escape closes the card', false !== strpos( $js, "Escape" ) );
check( 'keyboard focus opens the card', false !== strpos( $js, 'focusin' ) );
check( 'touch taps open it and a second tap follows the link', false !== strpos( $js, 'preventDefault' ) );
$css = file_get_contents( __DIR__ . '/../wp-plugin/ipob-glossary/assets/glossary.css' );
check( 'the link keeps a visible underline', false !== strpos( $css, 'text-decoration:underline' ) );
check( 'reduced motion is respected', false !== strpos( $css, 'prefers-reduced-motion' ) );
check( 'the card has a visible focus ring', false !== strpos( $css, ':focus-visible' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['g']['fail'] ? 'FAILURES: ' . $GLOBALS['g']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['g']['pass'] . " assertions)\n";
exit( $GLOBALS['g']['fail'] ? 1 : 0 );
