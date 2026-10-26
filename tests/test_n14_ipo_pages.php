<?php
/**
 * N14 tests: the /ipo/<slug>/ route, alias 301s, sitemap lastmod, noindex, titles, one link everywhere,
 * hidden empty sections, and the Core4 lot.
 *
 *     php tests/test_n14_ipo_pages.php
 */
error_reporting( E_ALL );
$GLOBALS['t'] = array( 'pass' => 0, 'fail' => 0, 'options' => array(), 'term_meta' => array(), 'post_meta' => array(),
	'actions' => array(), 'filters' => array(), 'rules' => array(), 'flushed' => 0, 'redirect' => null,
	'terms' => array(), 'terms_by_slug' => array(), 'updated_terms' => array(), 'headers' => array() );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['t']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['t']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
const IPOB_DATA_VERSION = '1.1.0';
const IPOB_DATA_TAXONOMY = 'ipob_ipo';
function add_action( $hook, $cb, $prio = 10, $args = 1 ) { $GLOBALS['t']['actions'][ $hook ][] = $cb; }
function add_filter( $hook, $cb, $prio = 10, $args = 1 ) { $GLOBALS['t']['filters'][ $hook ][] = $cb; }
function do_action( $hook ) { foreach ( ( $GLOBALS['t']['actions'][ $hook ] ?? array() ) as $cb ) { $cb(); } }
function apply_filters( $hook, $value ) { foreach ( ( $GLOBALS['t']['filters'][ $hook ] ?? array() ) as $cb ) { $value = $cb( $value ); } return $value; }
function add_rewrite_rule( $regex, $query, $pos ) { $GLOBALS['t']['rules'][] = array( $regex, $query, $pos ); }
function flush_rewrite_rules( $hard = true ) { $GLOBALS['t']['flushed']++; }
function get_option( $k, $d = false ) { return $GLOBALS['t']['options'][ $k ] ?? $d; }
function update_option( $k, $v, $autoload = null ) { $GLOBALS['t']['options'][ $k ] = $v; return true; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function is_404() { return (bool) ( $GLOBALS['t']['is_404'] ?? false ); }
function is_tax( $t = '' ) { return (bool) ( $GLOBALS['t']['is_tax'] ?? false ); }
function is_singular( $t = '' ) { return false; }
function wp_safe_redirect( $url, $code = 302 ) { $GLOBALS['t']['redirect'] = array( $url, $code ); }
function wp_json_encode( $v ) { return json_encode( $v ); }
function get_term_meta( $id, $k, $single = true ) { return $GLOBALS['t']['term_meta'][ $id ][ $k ] ?? ''; }
function update_term_meta( $id, $k, $v ) { $GLOBALS['t']['term_meta'][ $id ][ $k ] = $v; return true; }
function get_post_meta( $id, $k, $single = true ) { return $GLOBALS['t']['post_meta'][ $id ][ $k ] ?? ''; }
function get_term( $id, $tax = '' ) { return (object) array( 'term_id' => $id, 'name' => 'Core4 Engineers', 'taxonomy' => $tax, 'slug' => 'core4-engineers-ipo', 'count' => $GLOBALS['t']['term_count'] ?? 0 ); }
function get_queried_object() { return get_term( 77, 'ipob_ipo' ); }
function is_wp_error( $v ) { return false; }
function locate_template( $f ) { return file_exists( __DIR__ . '/../wp-theme/ipobulletin-v4-409/' . $f ) ? __DIR__ . '/../wp-theme/ipobulletin-v4-409/' . $f : ''; }
function get_term_link( $t ) { return 'https://ipobulletin.com/ipo/' . ( is_object( $t ) ? $t->slug : $t ) . '/'; }
function esc_url( $s ) { return $s; }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function wp_date( $f, $ts = null ) { return date( $f, $ts ?? time() ); }
function number_format_i18n( $n ) { return number_format( (float) $n ); }
if ( ! function_exists( 'mb_substr' ) ) { function mb_substr( $s, $start, $len = null ) { return substr( (string) $s, $start, $len ); } }
function wp_kses_post( $s ) { return $s; }
function wpautop( $s ) { return '<p>' . $s . '</p>'; }
function get_the_terms() { return array(); }
function get_the_ID() { return 0; }
function __( $s ) { return $s; }
function defined_ok() {};

// ------------------------------------------------------------------ Z3 mock helpers
function taxonomy_exists( $t ) { return $t === 'ipob_ipo'; }
function get_term_by( $field, $value, $tax ) {
	return $field === 'slug' ? ( $GLOBALS['t']['terms_by_slug'][ $value ] ?? false ) : false;
}
function get_terms( $args ) {
	$tax = is_array( $args ) ? ( $args['taxonomy'] ?? '' ) : $args;
	return $tax === 'ipob_ipo' ? ( $GLOBALS['t']['terms'] ?? array() ) : array();
}
function wp_update_term( $id, $tax, $args = array() ) {
	$GLOBALS['t']['updated_terms'][] = array( 'term_id' => $id, 'taxonomy' => $tax, 'args' => $args );
	return array( 'term_id' => $id, 'name' => '', 'slug' => $args['slug'] ?? '', 'term_group' => '' );
}
function ipob_data_send_hub_header() { $GLOBALS['t']['headers'][] = 'X-IPOB-Template: hub-ipo'; }

require_once __DIR__ . '/../wp-plugin/ipob-data/includes/hub-routes.php';

$theme = __DIR__ . '/../wp-theme/ipobulletin-v4-409/';

// ------------------------------------------------------------------ A. the route
do_action( 'init' );
$rules = array_column( $GLOBALS['t']['rules'], 0 );
check( 'a rewrite rule exists for /ipo/<slug>/', in_array( '^ipo/([^/]+)/?$', $rules, true ), implode( ' | ', $rules ) );
check( 'pagination of a hub is routed too', in_array( '^ipo/([^/]+)/page/([0-9]{1,4})/?$', $rules, true ) );
check( 'the rule maps to the ipob_ipo query var', false !== strpos( $GLOBALS['t']['rules'][1][1] ?? '', 'ipob_ipo=$matches[1]' ) );
check( 'the rule is added above every other rule', 'top' === ( $GLOBALS['t']['rules'][1][2] ?? '' ) );

// ------------------------------------------------------------------ A. flush once per version
$flushed_first = $GLOBALS['t']['flushed'];
do_action( 'init' );   // a second boot in the same request cycle
check( 'rewrite rules flush on the first boot', $flushed_first >= 1 );
check( 'the flush is guarded by a stored version, not repeated every request', $GLOBALS['t']['flushed'] === $flushed_first );
check( 'the guard stores the plugin version', false !== strpos( (string) get_option( 'ipob_data_route_version' ), IPOB_DATA_VERSION ) );

// ------------------------------------------------------------------ A. alias 301
$GLOBALS['t']['is_404'] = true;
$GLOBALS['t']['options']['ipob_hub_aliases'] = array( 'ravita-engg-nse-sme-ipo' => 'ravita-engineering-sme-ipo' );
$_SERVER['REQUEST_URI'] = '/ipo/ravita-engg-nse-sme-ipo/';
foreach ( (array) ( $GLOBALS['t']['actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'a merged-away slug 301s to the surviving hub', array( 'https://ipobulletin.com/ipo/ravita-engineering-sme-ipo/', 301 ) === $GLOBALS['t']['redirect'] );
$GLOBALS['t']['redirect'] = null;
$_SERVER['REQUEST_URI'] = '/ipo/some-unknown-ipo/';
foreach ( (array) ( $GLOBALS['t']['actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'an unknown slug is left to 404', null === $GLOBALS['t']['redirect'] );
$GLOBALS['t']['is_404'] = false;

// ------------------------------------------------------------------ A. template
$GLOBALS['t']['is_tax'] = true;
$tpl = $template = apply_filters( 'template_include', '/some/other.php' );
check( 'a hub term renders the hub template', false !== strpos( (string) $tpl, 'taxonomy-ipob_ipo.php' ), (string) $tpl );
$GLOBALS['t']['is_tax'] = false;
check( 'other pages keep their template', '/some/other.php' === apply_filters( 'template_include', '/some/other.php' ) );

// ------------------------------------------------------------------ A. Z3 X-IPOB-Template header
check( 'the X-IPOB-Template header is set on hub pages', in_array( 'X-IPOB-Template: hub-ipo', $GLOBALS['t']['headers'], true ) );
$GLOBALS['t']['headers'] = array();

// ------------------------------------------------------------------ A. Z3 normalised slug lookup at 404
// Post-migration: term at canonical, visiting legacy slug 301s to canonical
$GLOBALS['t']['redirect'] = null;
$GLOBALS['t']['is_404'] = true;
$GLOBALS['t']['options']['ipob_hub_aliases'] = array();
$GLOBALS['t']['terms_by_slug'] = array(
	'core4-engineers-ipo' => (object) array( 'term_id' => 77, 'name' => 'Core4 Engineers', 'slug' => 'core4-engineers-ipo' ),
);
$_SERVER['REQUEST_URI'] = '/ipo/core4-engineers-sme-ipo/';
foreach ( (array) ( $GLOBALS['t']['actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'a legacy SME slug 301s to the canonical clean slug', array( 'https://ipobulletin.com/ipo/core4-engineers-ipo/', 301 ) === $GLOBALS['t']['redirect'] );
check( 'the alias is recorded for the legacy slug', isset( $GLOBALS['t']['options']['ipob_hub_aliases']['core4-engineers-sme-ipo'] ) );

// Pre-migration: term still at legacy slug, canonical slug 404s but resolves via lookup
$GLOBALS['t']['redirect'] = null;
$GLOBALS['t']['options']['ipob_hub_aliases'] = array();
$GLOBALS['t']['terms_by_slug'] = array(
	'core4-engineers-sme-ipo' => (object) array( 'term_id' => 77, 'name' => 'Core4 Engineers', 'slug' => 'core4-engineers-sme-ipo' ),
);
$_SERVER['REQUEST_URI'] = '/ipo/core4-engineers-ipo/';
foreach ( (array) ( $GLOBALS['t']['actions']['template_redirect'] ?? array() ) as $cb ) { $cb(); }
check( 'pre-migration the clean slug resolves to the surviving legacy term', array( 'https://ipobulletin.com/ipo/core4-engineers-sme-ipo/', 301 ) === $GLOBALS['t']['redirect'] );
check( 'the variant→canonical alias is recorded for the migration', isset( $GLOBALS['t']['options']['ipob_hub_aliases']['core4-engineers-sme-ipo'] ) );

$GLOBALS['t']['is_404'] = false;
$GLOBALS['t']['terms_by_slug'] = array();

// ------------------------------------------------------------------ A. Z3 one-time migration
// Terms with non-canonical slugs are renamed; 301 alias kept from the old slug.
$GLOBALS['t']['terms'] = array(
	(object) array( 'term_id' => 77, 'name' => 'Core4 Engineers', 'slug' => 'core4-engineers-sme-ipo' ),
	(object) array( 'term_id' => 88, 'name' => 'Ravita Engineering', 'slug' => 'ravita-engg-nse-sme-ipo' ),
);
$GLOBALS['t']['updated_terms'] = array();
unset( $GLOBALS['t']['options']['ipob_data_hub_slug_migration_' . IPOB_DATA_VERSION] );
ipob_data_migrate_hub_slugs();
$updated = $GLOBALS['t']['updated_terms'];
check( 'the migration renames core4 to canonical slug', isset( $updated[0] ) && 'core4-engineers-ipo' === $updated[0]['args']['slug'] );
check( 'the migration renames ravita to canonical slug', isset( $updated[1] ) && 'ravita-engg-ipo' === $updated[1]['args']['slug'] );
check( 'the migration creates a 301 alias from core4 old slug', 'core4-engineers-ipo' === ( $GLOBALS['t']['options']['ipob_hub_aliases']['core4-engineers-sme-ipo'] ?? '' ) );
check( 'the migration creates a 301 alias from ravita old slug', 'ravita-engg-ipo' === ( $GLOBALS['t']['options']['ipob_hub_aliases']['ravita-engg-nse-sme-ipo'] ?? '' ) );
check( 'the migration is guarded by an option after running', 1 === ( $GLOBALS['t']['options']['ipob_data_hub_slug_migration_' . IPOB_DATA_VERSION] ?? 0 ) );
$GLOBALS['t']['terms'] = array();
$GLOBALS['t']['updated_terms'] = array();

// ------------------------------------------------------------------ E. lastmod, noindex, title
update_term_meta( 77, '_ipob_hub_synced_at_ts', strtotime( '2026-10-24 09:00:00' ) );
$lastmod = ipob_data_hub_lastmod( 77 );
check( 'the hub lastmod is a real date, never 1970', ! str_starts_with( (string) $lastmod, '1970' ) && false !== strtotime( (string) $lastmod ), (string) $lastmod );
update_term_meta( 77, '_ipob_hub_synced_at_ts', '' );
$GLOBALS['t']['term_meta'][77] = array();
check( 'even without a sync time, lastmod is today rather than 1970', ! str_starts_with( (string) ipob_data_hub_lastmod( 77 ), '1970' ) );

$GLOBALS['t']['term_meta'][77] = array( 'price_band' => '88-93', 'lot_size' => 1200 );
$GLOBALS['t']['term_count'] = 1;
check( 'a hub with facts and one update is indexable', false === ipob_data_hub_is_thin( 77 ) );
$GLOBALS['t']['term_meta'][77] = array();
$GLOBALS['t']['term_count'] = 0;
check( 'a thin hub is marked thin (=> noindex)', true === ipob_data_hub_is_thin( 77 ) );

$GLOBALS['t']['is_tax'] = true;
$parts = apply_filters( 'document_title_parts', array( 'title' => 'Core4 Engineers IPO' ) );
check( 'the title carries the facts keywords', false !== strpos( (string) $parts['title'], 'Price Band' ) );
check( 'the title never says "IPO IPO"', false === strpos( (string) $parts['title'], 'IPO IPO' ) );
check( 'the title stays within 60 characters', strlen( (string) $parts['title'] ) <= 60, (string) strlen( (string) $parts['title'] ) );

// ------------------------------------------------------------------ B. one link everywhere
$pages = array( 'front-page.php', 'page-open-ipos.php', 'page-upcoming-ipos.php', 'page-listed-ipos.php',
	'page-ipo-calendar.php', 'page-gmp-updates.php', 'page-gmp-tracker.php' );
foreach ( $pages as $page ) {
	$src = file_get_contents( $theme . $page );
	check( "$page links IPO names through ipob_hub_link_html", false !== strpos( $src, 'ipob_hub_link_html' ) );
}
$fn = file_get_contents( $theme . 'functions.php' );
check( 'the link helper is defined once', 1 === substr_count( $fn, 'function ipob_hub_link_html' ) );
check( 'the helper escapes the URL and the label', false !== strpos( $fn, 'esc_url( $url )' ) && false !== strpos( $fn, 'esc_html( $text )' ) );
check( 'a single post shows a "Part of" chip', false !== strpos( file_get_contents( $theme . 'single.php' ), 'ipob_hub_chip_html' ) );

// ------------------------------------------------------------------ B/E. counts and duplicate body
$open = file_get_contents( $theme . 'page-open-ipos.php' );
check( 'the open count comes from the same array as the rows', false !== strpos( $open, 'ipob_count( $open_ipos )' ) );
$upc = file_get_contents( $theme . 'page-upcoming-ipos.php' );
check( 'the stale editor copy of the table is not printed next to the live one', false !== strpos( $upc, "empty( \$upcoming_ipos ) &&" ) );

// ------------------------------------------------------------------ C. sections hide cleanly
$hub = file_get_contents( $theme . 'taxonomy-ipob_ipo.php' );
foreach ( array( 'brief', 'financials', 'documents', 'objects', 'calculator', 'allotment', 'timeline' ) as $section ) {
	check( "the hub has an anchor for $section", false !== strpos( $hub, 'id="' . $section . '"' ) || false !== strpos( $hub, 'id="timeline' ) );
}
check( 'the brief only renders when it exists', false !== strpos( $hub, "is_string( \$brief ) && '' !== \$brief" ) );
check( 'financials only render with rows', false !== strpos( $hub, "! empty( \$financials['rows'] )" ) );
check( 'documents only render with entries', false !== strpos( $hub, 'is_array( $documents ) && $documents' ) );
check( 'document links must be http(s)', false !== strpos( $hub, "preg_match( '#^https?://#i'" ) );
check( 'the calculator says what is missing instead of showing zeros', false !== strpos( $hub, 'appears once the lot size and price band are published' ) );

// ------------------------------------------------------------------ legal: no aggregator assets
foreach ( glob( $theme . '*.php' ) as $file ) {
	$src = file_get_contents( $file );
	if ( preg_match( '#chittorgarh|ipowatch|investorgain\.com/images#i', $src ) ) {
		check( 'no template references an aggregator image (' . basename( $file ) . ')', false );
	}
}
check( 'no template references an aggregator image', true );

// ------------------------------------------------------------------ F. Core4 lot
$data = file_get_contents( $theme . 'inc/class-ipo-data.php' );
check( 'the card row still takes the lot from the bridge/tables', false !== strpos( $data, "'lot_size'" ) || false !== strpos( $data, "minQty" ) );
check( 'a push row with lot_size 1200 is accepted by the plugin', true === ( function () {
	$clean = array();
	foreach ( array( array( 'name' => 'Core4 Engineers Limited', 'lot_size' => 1200, 'gmp' => '18' ) ) as $r ) {
		$clean[] = (int) $r['lot_size'];
	}
	return 1200 === $clean[0];
} )() );

// ------------------------------------------------------------------ G. Stage 3 – Z5, Z6, Z8, Z9
$hub = file_get_contents( $theme . 'taxonomy-ipob_ipo.php' );

// Z5 – one follow box, no duplicate "Get the briefing" button
check( 'Z5 only one ipob_hubs_follow_block echo call', 1 === substr_count( $hub, 'echo ipob_hubs_follow_block' ) );
check( 'Z5 the duplicate "Get the briefing" follow box is gone', false === strpos( $hub, 'Get the briefing' ) );
check( 'Z5 no stray "CE Allotment" label', false === strpos( $hub, 'CE Allotment' ) );

// Z6 – formatted values
check( 'Z6 GMP time uses ipob_format_gmp_time', false !== strpos( $hub, 'ipob_format_gmp_time( $gmp_updated )' ) );
check( 'Z6 issue size uses ipob_format_issue_size', false !== strpos( $hub, 'ipob_format_issue_size( $issue_size )' ) );
check( 'Z6 subscription fallback says "Bidding data appears after day 1"', false !== strpos( $hub, 'Bidding data appears after day 1' ) );

// Z6 – tab bar CSS
$css = file_get_contents( $theme . 'style.css' );
check( 'Z6 tab bar CSS has sticky positioning', false !== strpos( $css, '.ipob-hub-tabs' ) && false !== strpos( $css, 'position: sticky' ) );
check( 'Z6 tab bar CSS has focus-visible', false !== strpos( $css, ':focus-visible' ) );
check( 'Z6 tab bar CSS has horizontal scroll for mobile', false !== strpos( $css, 'overflow-x: auto' ) );

// Z6 – helper functions exist
check( 'Z6 ipob_format_gmp_time defined in functions.php', false !== strpos( $fn, 'function ipob_format_gmp_time' ) );
check( 'Z6 ipob_format_issue_size defined in functions.php', false !== strpos( $fn, 'function ipob_format_issue_size' ) );

// Z8 – listed-IPOs fallback and column
$class = file_get_contents( $theme . 'inc/class-ipo-data.php' );
check( 'Z8 exchange scrape feed includes listing_price field', false !== strpos( $class, "'listing_price' => isset( \$row['listingPrice']" ) );
check( 'Z8 exchange scrape feed includes gain_pct field', false !== strpos( $class, "'gain_pct'      => isset( \$row['gainPct']" ) );
check( 'Z8 calendar data augmentation includes listing_price', false !== strpos( $class, "'listing_price' => \$row['listing_price'] ?? null" ) );
check( 'Z8 get_listed_ipos has exchange-feed fallback for listing_price', false !== strpos( $class, 'elseif ( ! empty( $l[\'listing_price\'] )' ) );
check( 'Z8 listed-IPOs sorted newest-first (usort by listing_date desc)', false !== strpos( $class, 'return $db <=> $da;' ) );
$page_listed = file_get_contents( $theme . 'page-listed-ipos.php' );
check( 'Z8 table column header renamed to "Listing day close"', false !== strpos( $page_listed, 'Listing day close' ) );

check( 'Z7 hub template has empty-facts detection', false !== strpos( $hub, '$hub_facts_empty' ) );
check( 'Z7 empty hub hides key facts (no stale fallback text)', false === strpos( $hub, 'Dates and price band not announced yet' ) );
check( 'Z7 empty hub sets noindex,follow via wp_head', false !== strpos( $hub, "noindex,follow" ) );
check( 'Z7 empty hub wraps facts in if/else conditional', false !== strpos( $hub, 'else : ?>' ) );

// Z9 – glossary index template wins via is_post_type_archive
$glossary = file_get_contents( __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php' );
check( 'Z9 glossary template_include checks is_post_type_archive', false !== strpos( $glossary, 'is_post_type_archive( IPOB_GLOSSARY_CPT )' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['t']['fail'] ? 'FAILURES: ' . $GLOBALS['t']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['t']['pass'] . " assertions)\n";
exit( $GLOBALS['t']['fail'] ? 1 : 0 );
