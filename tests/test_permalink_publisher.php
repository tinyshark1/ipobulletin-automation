<?php
/**
 * A5: PHP-level tests for publisher URL assignment.
 *    php tests/test_permalink_publisher.php
 */

// --- WordPress stubs ---
$GLOBALS['_wp_options'] = array();
function get_option( $key, $default = false ) {
    if ( $key === 'home' || $key === 'siteurl' ) return 'https://ipobulletin.com';
    return $GLOBALS['_wp_options'][ $key ] ?? $default;
}
function update_option( $key, $value, $autoload = false ) {
    $GLOBALS['_wp_options'][ $key ] = $value;
    return true;
}
function home_url( $path = '' ) {
    return 'https://ipobulletin.com' . $path;
}

// --- Core classification functions (mirrors ipob-permalinks A5) ---
function ipob_permalink_classify_type( string $title ): string {
	$t = strtolower( $title );
	$map = array(
		'gmp'               => array( 'gmp', 'grey market premium' ),
		'subscription-status' => array( 'subscription', 'subscribed', 'oversubscription', 'bid' ),
		'allotment-status'   => array( 'allotment', 'allot', 'lottery', 'basis' ),
		'listing'            => array( 'listing', 'debut', 'listed', 'trading', 'listing day' ),
		'review'             => array( 'review', 'analysis', 'valuation', 'results', 'profit', 'earnings', 'target price', 'peer' ),
		'guide'              => array( 'how to', 'how-to', 'guide', 'explained', 'what is', 'beginner', '101', 'step by step', 'demystify' ),
	);
	foreach ( $map as $type => $kws ) {
		foreach ( $kws as $kw ) {
			if ( strpos( $t, $kw ) !== false ) return $type;
		}
	}
	return 'news';
}

function ipob_permalink_classify_company( string $title ): ?array {
	$aliases = get_option( 'ipob_company_aliases', array() );
	if ( empty( $aliases ) ) return null;
	$title_lower = strtolower( html_entity_decode( $title ) );
	$best = null; $best_len = 0;
	foreach ( $aliases as $entry ) {
		foreach ( $entry['aliases'] as $alias ) {
			if ( strlen( $alias ) < 3 ) continue;
			if ( strpos( $title_lower, $alias ) !== false && strlen( $alias ) > $best_len ) {
				$best = $entry; $best_len = strlen( $alias );
			}
		}
	}
	return $best;
}

function ipob_permalink_slugify( string $title ): string {
	$t = strtolower( html_entity_decode( $title ) );
	$t = preg_replace( '/[^\w\s-]/', ' ', $t );
	$stop = array( 'the','a','an','and','or','of','to','in','on','for','with','at','by','from','is','are',
		'was','were','be','been','as','it','its','this','that','these','those','your','you','we','our',
		'ipo','sme','ltd','limited','update','news','today','latest','how','what','why','when','get',
		'all','about','upcoming','live','check','status','review' );
	$words = preg_split( '/[\s-]+/', $t, -1, PREG_SPLIT_NO_EMPTY );
	$words = array_filter( $words, function( $w ) use ( $stop ) {
		return $w !== '' && !in_array( $w, $stop ) && !( ctype_digit( $w ) && strlen( $w ) >= 4 );
	} );
	$words = array_slice( $words, 0, 6 );
	$slug = preg_replace( '/-+/', '-', implode( '-', $words ) );
	return rtrim( substr( $slug, 0, 60 ), '-' );
}

function ipob_permalink_build_url( array $company, string $title, string $ptype ): string {
	$slug = $company['slug']; $ctype = $company['ctype']; $base = home_url( '/' );
	if ( $ctype === 'ipo' )         return $base . "ipo/{$slug}/{$ptype}/";
	if ( $ctype === 'stock' || $ctype === 'listed' ) return $base . "stocks/{$slug}/" . ipob_permalink_slugify( $title ) . "/";
	if ( $ctype === 'index' )       return $base . "index/{$slug}/" . ipob_permalink_slugify( $title ) . "/";
	return $base . 'news/' . ipob_permalink_slugify( $title ) . '/';
}

update_option( 'ipob_company_aliases', array(
	array( 'name' => 'Oil India Limited', 'slug' => 'oil', 'ctype' => 'stock', 'aliases' => array( 'oil india limited', 'oil india', 'oil' ) ),
	array( 'name' => 'Coal India Limited', 'slug' => 'coalindia', 'ctype' => 'stock', 'aliases' => array( 'coal india limited', 'coal india', 'coalindia' ) ),
	array( 'name' => 'Fusion CX IPO', 'slug' => 'fusion-cx-ipo', 'ctype' => 'ipo', 'aliases' => array( 'fusion cx ipo', 'fusion cx', 'fusion' ) ),
	array( 'name' => 'Nifty 50', 'slug' => 'nifty-50', 'ctype' => 'index', 'aliases' => array( 'nifty 50', 'nifty', 'nifty-50' ) ),
) );

$passed = 0; $failed = 0;
function assert_eq( $actual, $expected, $label ) {
	global $passed, $failed;
	if ( $actual === $expected ) { echo "PASS $label\n"; $passed++; }
	else { echo "FAIL $label: expected '$expected', got '$actual'\n"; $failed++; }
}
function assert_true( $cond, $label ) {
	global $passed, $failed;
	if ( $cond ) { echo "PASS $label\n"; $passed++; }
	else { echo "FAIL $label\n"; $failed++; }
}

assert_eq( ipob_permalink_classify_type( 'GMP today: Top gainers' ), 'gmp', 'type_gmp' );
assert_eq( ipob_permalink_classify_type( 'Allotment status check' ), 'allotment-status', 'type_allotment' );
assert_eq( ipob_permalink_classify_type( 'Subscription fully subscribed' ), 'subscription-status', 'type_subscription' );
assert_eq( ipob_permalink_classify_type( 'Listing day surge' ), 'listing', 'type_listing' );
assert_eq( ipob_permalink_classify_type( 'Q2 results analysis' ), 'review', 'type_review' );
assert_eq( ipob_permalink_classify_type( 'How to apply for IPO' ), 'guide', 'type_guide' );
assert_eq( ipob_permalink_classify_type( 'Market opens higher' ), 'news', 'type_news' );

$c = ipob_permalink_classify_company( 'Oil India Limited Q2 results' );
assert_eq( $c['name'], 'Oil India Limited', 'co_name' );
assert_eq( $c['slug'], 'oil', 'co_slug' );
assert_eq( $c['ctype'], 'stock', 'co_ctype' );
assert_true( ipob_permalink_classify_company( 'No matching company here' ) === null, 'co_no_match' );

$c3 = ipob_permalink_classify_company( 'Nifty 50 hits record high' );
assert_eq( $c3['ctype'], 'index', 'co_index_ctype' );

assert_eq( ipob_permalink_build_url( $c, 'Oil India Limited Q2 results', 'review' ),
	'https://ipobulletin.com/stocks/oil/oil-india-q2-results/', 'url_stock' );
assert_eq( ipob_permalink_build_url( $c3, 'Nifty 50 hits record high', 'news' ),
	'https://ipobulletin.com/index/nifty-50/nifty-50-hits-record-high/', 'url_index' );

$c4 = ipob_permalink_classify_company( 'Fusion CX IPO allotment status' );
assert_eq( ipob_permalink_build_url( $c4, 'Fusion CX IPO allotment status', 'allotment-status' ),
	'https://ipobulletin.com/ipo/fusion-cx-ipo/allotment-status/', 'url_ipo' );

assert_eq( ipob_permalink_slugify( 'How to apply for an IPO via UPI' ), 'apply-via-upi', 'slug_basic' );
assert_eq( ipob_permalink_slugify( 'GMP: Top gainers and outlook' ), 'gmp-top-gainers-outlook', 'slug_today' );
assert_eq( ipob_permalink_classify_type( 'Anchor investors in IPOs' ), 'news', 'no_co_type' );
assert_true( strpos( ipob_permalink_build_url( $c, 'Test', 'news' ), 'https://' ) === 0, 'url_absolute' );

echo "\n" . ( $failed === 0 ? "ALL TESTS PASSED" : "$failed FAILURES" ) . " ($passed passed)\n";
exit( $failed === 0 ? 0 : 1 );
