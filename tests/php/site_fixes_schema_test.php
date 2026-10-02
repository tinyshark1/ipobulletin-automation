<?php
/**
 * ipob-site-fixes schema clean-up, against the JSON-LD older posts (e.g. 1762, 2573, 3229) still print.
 *   php tests/php/site_fixes_schema_test.php    (exit 0 = pass)
 */
define( 'ABSPATH', __DIR__ . '/' );
function add_action() {}
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function wp_json_encode( $d, $f = 0 ) { return json_encode( $d, $f ); }
require dirname( __DIR__, 2 ) . '/wp-plugin/ipob-site-fixes/includes/schema-clean.php';

$fails = 0;
function check( $cond, $msg ) {
	global $fails;
	echo ( $cond ? 'PASS ' : 'FAIL ' ) . $msg . "\n";
	$fails += $cond ? 0 : 1;
}

// The shape live posts from ~22–29 Sep print (credential claims on the author, a reviewer, a nested Person).
$real = '{"@context":"https://schema.org","@graph":[{"@type":"NewsArticle","@id":"https://ipobulletin.com/ipo-news-analysis/x/#article",'
	. '"headline":"Delta Foods SME IPO: issue details","datePublished":"2026-09-24T09:00:00+05:30",'
	. '"author":{"@type":"Person","name":"Raj Verma","url":"https://ipobulletin.com/author/raj/",'
	. '"hasCredential":[{"@type":"EducationalOccupationalCredential","credentialCategory":"Fact-Checking Standard",'
	. '"name":"7-Source Verification Framework (SEBI, NSE, BSE, RHP, Registrar, Exchange Notices, Company Filings)"},'
	. '{"@type":"EducationalOccupationalCredential","credentialCategory":"Fact-Checking Standard",'
	. '"name":"7-Source Multi-Tracker Cross-Verification Protocol"}]},'
	. '"reviewedBy":{"@type":"Person","name":"Editorial Desk","hasCredential":{"@type":"EducationalOccupationalCredential","name":"x"}},'
	. '"publisher":{"@type":"Organization","name":"IPO Bulletin","logo":{"@type":"ImageObject","url":"https://ipobulletin.com/logo.png"}},'
	. '"image":{"@type":"ImageObject","url":"https://ipobulletin.com/a.jpg","license":"https://ipobulletin.com/image-licence/"}},'
	. '{"@type":"Person","@id":"https://ipobulletin.com/#raj","name":"Raj Verma","hasCredential":{"@type":"EducationalOccupationalCredential","name":"y"}}]}';

$html = "<html><head>\n<script type=\"application/ld+json\" class=\"aioseo-schema\">\n$real\n</script>\n"
	. "<script type='application/ld+json'>{\"@context\":\"https://schema.org\",\"@type\":\"WebSite\",\"name\":\"IPO Bulletin\"}</script>\n"
	. "<script type=\"application/ld+json\">{ this is not json </script>\n"
	. "<script>var x = {\"hasCredential\": 1};</script>\n</head><body>7-Source Verification Framework in body text stays</body></html>";

$out = ipob_sf_schema_clean_html( $html );
preg_match_all( '#<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>#is', $out, $m );
$first = json_decode( trim( $m[1][0] ), true );

check( is_array( $first ), 'cleaned block is valid JSON' );
check( false === strpos( $m[1][0], 'hasCredential' ) && false === strpos( $m[1][0], 'EducationalOccupationalCredential' ), 'every hasCredential removed (author, reviewer, @graph Person)' );
check( false === strpos( $m[1][0], '7-Source' ), 'no "7-Source …" credential names left in JSON-LD' );
check( ! isset( $first['@graph'][0]['reviewedBy'] ), 'reviewedBy removed' );
check( $first['@graph'][0]['author'] === array( '@type' => 'Organization', 'name' => 'Team IPO Bulletin', 'url' => 'https://ipobulletin.com/about-us/' ), 'author is Organization Team IPO Bulletin (/about-us/)' );
check( $first['@graph'][0]['headline'] === 'Delta Foods SME IPO: issue details' && $first['@graph'][0]['datePublished'] === '2026-09-24T09:00:00+05:30', 'everything else kept' );
check( $first['@graph'][0]['image']['license'] === 'https://ipobulletin.com/image-licence/' && $first['@graph'][0]['publisher']['name'] === 'IPO Bulletin', 'image licence and publisher untouched' );
check( false !== strpos( $out, 'class="aioseo-schema"' ), 'script tag attributes kept' );
check( false !== strpos( $out, "<script type='application/ld+json'>{\"@context\":\"https://schema.org\",\"@type\":\"WebSite\",\"name\":\"IPO Bulletin\"}</script>" ), 'clean blocks left byte-for-byte' );
check( false !== strpos( $out, '{ this is not json </script>' ), 'unparseable block left untouched' );
check( false !== strpos( $out, 'var x = {"hasCredential": 1};' ) && false !== strpos( $out, 'body text stays' ), 'non-JSON-LD scripts and page text untouched' );
check( ipob_sf_schema_clean_html( '<p>no schema</p>' ) === '<p>no schema</p>', 'pages without JSON-LD unchanged' );
$tag = ipob_sf_schema_clean_html( '<script type="application/ld+json">{"name":"a\\u003c/script\\u003e\\u003cb\\u003e","hasCredential":1}</script>' );
check( substr_count( $tag, '</script>' ) === 1 && false === strpos( $tag, 'hasCredential' ) && false !== strpos( $tag, '\\u003C/script\\u003E' ),
	're-serialised strings stay escaped, so they cannot close the script tag (JSON_HEX_TAG)' );

echo "\n$fails failure(s)\n";
exit( $fails ? 1 : 0 );
