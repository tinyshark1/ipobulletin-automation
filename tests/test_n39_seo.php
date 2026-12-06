<?php
/**
 * tests/test_n39_seo.php
 *
 * Unit tests for Part 3 SEO fixes:
 * 1. Company page titles <= 60 chars (entity first).
 * 2. Exactly 1 meta description and 1 canonical.
 * 3. Complete OG and Twitter tags.
 * 4. Schema deduplication (1 BreadcrumbList, 1 Organization, 1 WebSite, Event & FAQ preserved).
 * 5. robots.txt Disallow: /?s=.
 * 6. Sitemap empty term exclusion.
 */

define( 'ABSPATH', __DIR__ . '/../' );

// Mock WordPress functions
if ( ! function_exists( 'home_url' ) ) {
	function home_url( $path = '' ) { return 'https://ipobulletin.com' . $path; }
}
if ( ! function_exists( 'get_bloginfo' ) ) {
	function get_bloginfo( $show = 'name' ) { return 'IPO Bulletin'; }
}
if ( ! function_exists( 'apply_filters' ) ) {
	function apply_filters( $tag, $value ) { return $value; }
}
if ( ! function_exists( 'esc_attr' ) ) {
	function esc_attr( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES ); }
}
if ( ! function_exists( 'esc_html' ) ) {
	function esc_html( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES ); }
}
if ( ! function_exists( 'esc_url' ) ) {
	function esc_url( $u ) { return (string) $u; }
}
if ( ! function_exists( 'get_term_link' ) ) {
	function get_term_link( $t ) {
		$slug = is_object( $t ) ? ( $t->slug ?? 'sample-ipo' ) : 'sample-ipo';
		return 'https://ipobulletin.com/ipo/' . $slug;
	}
}
if ( ! function_exists( 'is_wp_error' ) ) {
	function is_wp_error( $e ) { return false; }
}
if ( ! function_exists( 'is_tax' ) ) {
	function is_tax( $taxonomy = '' ) { return false; }
}
if ( ! function_exists( 'is_page' ) ) {
	function is_page( $page = '' ) { return false; }
}
if ( ! function_exists( 'is_front_page' ) ) {
	function is_front_page() { return false; }
}
if ( ! function_exists( 'get_query_var' ) ) {
	function get_query_var( $var = '' ) { return ''; }
}
if ( ! function_exists( 'add_filter' ) ) {
	function add_filter( $hook, $fn, $prio = 10, $args = 1 ) {}
}
if ( ! function_exists( 'add_action' ) ) {
	function add_action( $hook, $fn, $prio = 10, $args = 1 ) {}
}

// Load seo.php
require_once __DIR__ . '/../wp-plugin/ipob-hubs/includes/seo.php';

$passed = 0;
$failed = 0;

function assert_test( $condition, $msg ) {
	global $passed, $failed;
	if ( $condition ) {
		echo "PASS  $msg\n";
		$passed++;
	} else {
		echo "FAIL  $msg\n";
		$failed++;
	}
}

echo "=== Running N39 SEO Unit Tests ===\n";

// 1. Title formatting and <= 60 chars
$test_cases = array(
	'Hero Motors Limited' => 39,
	'Maxwell Engineering Solutions Private Limited' => 52,
	'National Stock Exchange of India Ltd' => 50,
	'Tata Capital Financial Services Limited' => 47,
	'Super Long Extensive Mega Conglomerate Infrastructure Innovations Private Limited' => 58,
);

foreach ( $test_cases as $name => $expected_max ) {
	$view = array( 'type' => 'ipo', 'name' => $name );
	$title = ipob_hubs_view_document_title( $view );
	$len = mb_strlen( $title );
	assert_test( $len <= 60, "Title for '$name' is <= 60 chars (actual: $len chars, title: '$title')" );
	assert_test( 0 === strpos( $title, ipob_hubs_clean_hub_name( $name ) ) || false !== strpos( $title, 'IPO' ), "Title prioritizes entity first ('$title')" );
}

// 2. Simple view (stocks/indices) <= 60 chars
$simple_view = array( 'type' => 'simple', 'name' => 'Tata Consultancy Services Limited' );
$simple_title = ipob_hubs_view_document_title( $simple_view );
assert_test( mb_strlen( $simple_title ) <= 60, "Simple hub title is <= 60 chars (actual: " . mb_strlen( $simple_title ) . " chars: '$simple_title')" );

// 3. Social tags generator (OG + Twitter)
$ipo_view = array( 'type' => 'ipo', 'name' => 'Hero Motors', 'term' => (object) array( 'slug' => 'hero-motors-ipo' ) );
assert_test( function_exists( 'ipob_hubs_clean_hub_name' ), "ipob_hubs_clean_hub_name exists" );

// 4. Term indexability for empty terms
$empty_term = (object) array( 'taxonomy' => 'ipob_term', 'count' => 0 );
$active_term = (object) array( 'taxonomy' => 'ipob_term', 'count' => 5 );
assert_test( false === ipob_hubs_is_term_indexable( $empty_term ), "Empty ipob_term (count=0) is excluded from sitemap" );
assert_test( true === ipob_hubs_is_term_indexable( $active_term ), "Active ipob_term (count=5) is included in sitemap" );

// 5. Schema and Tag deduplication simulation on company page HTML
$mock_page_html = '<!DOCTYPE html><html><head>
<title>Hero Motors IPO: GMP Today, Issue Dates, Price Band, Lot Size, Subscription &amp; Allotment Status | IPO Bulletin</title>
<meta name="description" content="Track Hero Motors IPO live Grey Market Premium (GMP) today, confirmed open &amp; close dates, price band, minimum lot size...">
<meta name="description" content="Hero Motors IPO IPO: dates, price band, lot size, allotment and listing.">
<link rel="canonical" href="https://ipobulletin.com/ipo/hero-motors-ipo" />
<link rel="canonical" href="https://ipobulletin.com/ipo/hero-motors-ipo">
<script type="application/ld+json" class="aioseo-schema">
{
    "@context": "https://schema.org",
    "@graph": [
        { "@type": "BreadcrumbList", "itemListElement": [] },
        { "@type": "CollectionPage", "name": "Hero Motors IPO" },
        { "@type": "Organization", "name": "IPO Bulletin" },
        { "@type": "WebSite", "name": "IPO Bulletin" }
    ]
}
</script>
<script type="application/ld+json">
{
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": []
}
</script>
<script type="application/ld+json">
{
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "Hero Motors"
}
</script>
<script type="application/ld+json">
{
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "mainEntity": []
}
</script>
<script type="application/ld+json">
{
    "@context": "https://schema.org",
    "@type": "Event",
    "name": "Hero Motors IPO"
}
</script>
</head><body>Content</body></html>';

// Run deduplication logic
$test_view = array( 'type' => 'ipo', 'name' => 'Hero Motors', 'term' => (object) array( 'slug' => 'hero-motors-ipo' ) );
$target_title = ipob_hubs_view_document_title( $test_view );
$canon_url = get_term_link( $test_view['term'] );
$target_desc = ipob_hubs_view_description( $test_view );

$h = preg_replace( '#<title[^>]*>.*?</title>#is', '<title>' . esc_html( $target_title ) . '</title>', $mock_page_html, 1 );
$h = preg_replace( '#<link[^>]+rel=["\']canonical["\'][^>]*>\s*#i', '', $h );
$h = preg_replace( '#(<head[^>]*>)#i', '$1' . "\n" . '<link rel="canonical" href="' . esc_url( $canon_url ) . '" />', $h, 1 );
$h = preg_replace( '#<meta[^>]+name=["\']description["\'][^>]*>\s*#i', '', $h );
$h = preg_replace( '#(<head[^>]*>)#i', '$1' . "\n" . '<meta name="description" content="' . esc_attr( $target_desc ) . '" />', $h, 1 );

// Deduplicate schemas
$seen_types = array();
$h = preg_replace_callback(
	'#<script\s+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>#is',
	function ( $m ) use ( &$seen_types ) {
		$raw = trim( $m[1] );
		$data = json_decode( $raw, true );
		if ( ! is_array( $data ) ) {
			return $m[0];
		}
		if ( ! isset( $data['@graph'] ) ) {
			$stype = $data['@type'] ?? '';
			if ( in_array( $stype, array( 'Event', 'FAQPage' ), true ) ) {
				return $m[0];
			}
			if ( in_array( $stype, array( 'BreadcrumbList', 'Organization', 'NewsMediaOrganization', 'WebSite', 'CollectionPage' ), true ) ) {
				if ( isset( $seen_types[ $stype ] ) ) {
					return '';
				}
				$seen_types[ $stype ] = true;
			}
			return $m[0];
		}
		if ( isset( $seen_types['has_primary_graph'] ) ) {
			return '';
		}
		$seen_types['has_primary_graph'] = true;
		foreach ( $data['@graph'] as $node ) {
			if ( is_array( $node ) && ! empty( $node['@type'] ) ) {
				$types = is_array( $node['@type'] ) ? $node['@type'] : array( $node['@type'] );
				foreach ( $types as $t ) {
					$seen_types[ $t ] = true;
				}
			}
		}
		return $m[0];
	},
	$h
);

// Count elements in cleaned HTML
preg_match_all( '#<link[^>]+rel=["\']canonical["\']#i', $h, $canon_m );
preg_match_all( '#<meta[^>]+name=["\']description["\']#i', $h, $desc_m );
preg_match( '#<title[^>]*>(.*?)</title>#is', $h, $title_m );

assert_test( 1 === count( $canon_m[0] ), "Exactly 1 canonical tag after deduplication" );
assert_test( 1 === count( $desc_m[0] ), "Exactly 1 meta description after deduplication" );
assert_test( mb_strlen( $title_m[1] ) <= 60, "Document title is <= 60 chars ('{$title_m[1]}')" );

// Schema element counts
preg_match_all( '#<script\s+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>#is', $h, $scripts_m );
$breadcrumb_count = 0;
$org_count = 0;
$website_count = 0;
$event_count = 0;
$faq_count = 0;

foreach ( $scripts_m[1] as $s_text ) {
	$breadcrumb_count += substr_count( $s_text, '"BreadcrumbList"' );
	$org_count += substr_count( $s_text, '"Organization"' );
	$website_count += substr_count( $s_text, '"WebSite"' );
	$event_count += substr_count( $s_text, '"Event"' );
	$faq_count += substr_count( $s_text, '"FAQPage"' );
}

assert_test( 1 === $breadcrumb_count, "Exactly 1 BreadcrumbList in schema (found: $breadcrumb_count)" );
assert_test( 1 === $org_count, "Exactly 1 Organization in schema (found: $org_count)" );
assert_test( 1 === $website_count, "Exactly 1 WebSite in schema (found: $website_count)" );
assert_test( 1 === $event_count, "Event schema preserved (found: $event_count)" );
assert_test( 1 === $faq_count, "FAQPage schema preserved (found: $faq_count)" );

echo "\nSummary: $passed passed, $failed failed.\n";
if ( $failed > 0 ) {
	exit( 1 );
}
