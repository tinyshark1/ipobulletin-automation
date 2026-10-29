<?php
define( 'ABSPATH', __DIR__ );
function is_admin() { return false; } function is_feed() { return false; }
function is_singular($c='') { return false; }
function esc_url_raw( $s ) { return $s; } function esc_attr( $s ) { return htmlspecialchars($s, ENT_QUOTES); }
require_once 'n33/test_recursion.php';

$json = json_decode( file_get_contents( 'wp-plugin/ipob-glossary/data/glossary_terms.json' ), true );
$terms = array();
foreach ( $json['terms'] as $t ) {
	$terms[ $t['slug'] ] = array(
		'title' => $t['title'],
		'short' => $t['short'] ?? '',
		'kind'  => $t['kind'] ?? 'term',
		'url'   => 'https://ipobulletin.com/glossary/' . $t['slug'] . '/'
	);
}

$needles = array();
foreach ( $terms as $slug => $t ) {
	$title = $t['title'];
	$needles[ $title ] = $slug;
	if ( preg_match( '/^(.+?)\s*\((.+?)\)$/', $title, $m ) ) {
		$primary = trim( $m[1] );
		$alt     = trim( $m[2] );
		if ( strlen( $primary ) >= 2 && ! isset( $needles[ $primary ] ) ) {
			$needles[ $primary ] = $slug;
		}
		if ( strlen( $alt ) >= 3 && ! isset( $needles[ $alt ] ) ) {
			$needles[ $alt ] = $slug;
		}
	}
}
uksort( $needles, function ( $a, $b ) { return strlen( $b ) <=> strlen( $a ); } );

$html = '<p>The grey market premium or GMP signal is strong. Apply using ASBA before RHP details close.</p>';
$doc = new DOMDocument();
libxml_use_internal_errors( true );
@$doc->loadHTML( '<?xml encoding="utf-8" ?><div id="ipob-glossary-wrap">' . $html . '</div>', LIBXML_HTML_NOIMPLIED | LIBXML_HTML_NODEFDTD );
libxml_clear_errors();
$wrap = $doc->getElementById( 'ipob-glossary-wrap' );

$res = link_terms_in_doc( $doc, $wrap, $needles, $terms, 10 );
$out = '';
foreach ( $wrap->childNodes as $child ) {
	$out .= $doc->saveHTML( $child );
}
echo "RESULT: " . $out . "\n";
echo "LINKED TERMS: " . implode( ', ', array_keys( $res['linked'] ) ) . "\n";
