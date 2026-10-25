<?php
/**
 * N22 Part 2.3: Test the link policy - outbound links to financial
 * institutions (SEBI, NSE, etc.) are rewritten to internal glossary pages.
 * Root/homepage links are rewritten; deep links stay as-is with new tab + noopener.
 *
 *     php tests/test_glossary_links.php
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
function register_activation_hook() {} function register_deactivation_hook() {}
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
function wp_trash_post() { return 0; }
function update_option() { return true; }
function wp_create_nonce() { return 'nonce'; }
function admin_url() { return ''; }
function current_user_can() { return false; }
function get_the_ID() { return 0; }
function wp_die() { die(); }
function wp_safe_redirect() {}
function wp_redirect() {} function add_query_arg() { return ''; }
function wp_verify_nonce() { return true; }
function wp_json_encode( $d ) { return json_encode( $d ); }
function wp_head() {} function is_post_type_archive() { return false; } function the_post() {}

$json = json_decode( file_get_contents( __DIR__ . '/../wp-plugin/ipob-glossary/data/glossary_terms.json' ), true );
$GLOBALS['g']['posts'] = array();
$GLOBALS['g']['meta'] = array();
$i = 200;
foreach ( $json['terms'] as $t ) {
	$GLOBALS['g']['posts'][] = (object) array(
		'ID' => $i, 'post_name' => $t['slug'], 'post_title' => $t['title'],
		'post_excerpt' => '', 'post_content' => '', 'post_date' => '2024-01-01 00:00:00',
		'post_status' => 'publish'
	);
	$GLOBALS['g']['meta'][ $i ]['_ipob_definition'] = $t['definition'];
	$GLOBALS['g']['meta'][ $i ]['_ipob_short'] = $t['short'];
	$GLOBALS['g']['meta'][ $i ]['_ipob_kind'] = $t['kind'];
	$i++;
}
function get_posts( $args = array() ) {
	if ( isset( $args['name'] ) ) {
		$result = array();
		foreach ( $GLOBALS['g']['posts'] as $p ) {
			if ( $p->post_name === $args['name'] ) { $result[] = $p; }
		}
		return $result;
	}
	return $GLOBALS['g']['posts'];
}

require_once __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php';

// --- Test: root links are rewritten ---
$in = '<p>Regulatory oversight: <a href="https://www.sebi.gov.in/">SEBI</a>.';
$in .= ' Markets: <a href="https://www.nseindia.com">NSE</a> and <a href="https://www.bseindia.com">BSE</a>.';
$in .= ' Depositories: <a href="https://nsdl.co.in">NSDL</a> and <a href="https://www.cdslindia.com">CDSL</a>.</p>';
$out = ipob_glossary_link_policy( $in );

check( 'sebi.gov.in root link rewritten to /glossary/sebi',
	false !== strpos( $out, 'href="https://ipobulletin.com/glossary/sebi/"' ) );
check( 'sebi.gov.in original preserved in data attribute',
	false !== strpos( $out, 'data-ipob-original="https://www.sebi.gov.in/"' ) );
check( 'nseindia.com root link rewritten to /glossary/nse',
	false !== strpos( $out, 'href="https://ipobulletin.com/glossary/nse/"' ) );
check( 'bseindia.com root link rewritten to /glossary/bse',
	false !== strpos( $out, 'href="https://ipobulletin.com/glossary/bse/"' ) );
check( 'nsdl.co.in root link rewritten to /glossary/nsdl',
	false !== strpos( $out, 'href="https://ipobulletin.com/glossary/nsdl/"' ) );
check( 'cdslindia.com root link rewritten to /glossary/cdsl',
	false !== strpos( $out, 'href="https://ipobulletin.com/glossary/cdsl/"' ) );

// --- Test: deep links are unchanged but get target=_blank rel=noopener ---
$deep = '<p>See <a href="https://www.nseindia.com/api/ipo-market-reports">NSE IPO report</a>.</p>';
$out_deep = ipob_glossary_link_policy( $deep );
check( 'deep link to NSE document is NOT rewritten',
	false === strpos( $out_deep, 'href="https://ipobulletin.com/glossary/nse/"' ) );
check( 'deep link keeps original href',
	false !== strpos( $out_deep, 'href="https://www.nseindia.com/api/ipo-market-reports"' ) );
check( 'deep link gets target=_blank',
	false !== strpos( $out_deep, 'target="_blank"' ) );
check( 'deep link gets rel=noopener',
	false !== strpos( $out_deep, 'rel="noopener"' ) );

// Deep link to SEBI circular
$deep2 = '<p><a href="https://www.sebi.gov.in/sebi/data/periodics.xml">SEBI circular</a></p>';
$out_deep2 = ipob_glossary_link_policy( $deep2 );
check( 'deep link to SEBI circular is NOT rewritten',
	false === strpos( $out_deep2, 'href="https://ipobulletin.com/glossary/sebi/"' ) );
check( 'deep link to SEBI circular keeps original href',
	false !== strpos( $out_deep2, 'href="https://www.sebi.gov.in/sebi/data/periodics.xml"' ) );

// --- Test: plain text mentions without links are NOT rewritten ---
$plain = '<p>SEBI regulates the market. NSE operates the exchange.</p>';
$out_plain = ipob_glossary_link_policy( $plain );
check( 'plain text is not modified by link policy', $plain === $out_plain );

// --- Test: non-entity links are left untouched ---
$ext = '<p>See <a href="https://en.wikipedia.org/wiki/IPO">Wikipedia</a>.</p>';
$out_ext = ipob_glossary_link_policy( $ext );
check( 'non-entity links left untouched', false !== strpos( $out_ext, 'wikipedia.org' ) );
check( 'non-entity links do not get target=_blank', false === strpos( $out_ext, 'target="_blank"' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['g']['fail'] ? 'FAILURES: ' . $GLOBALS['g']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['g']['pass'] . " assertions)\n";
exit( $GLOBALS['g']['fail'] ? 1 : 0 );
