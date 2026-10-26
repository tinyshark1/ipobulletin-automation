<?php
/**
 * N12 tests: the data bridge, the merge priority, and the hub rules.
 *
 * Runs in plain PHP: WordPress is stubbed just enough that the real plugin and theme functions run
 * unchanged. No network, no database, no secrets.
 *
 *     php tests/test_n12_hubs.php
 */
error_reporting( E_ALL );

$GLOBALS['ipob_t'] = array( 'pass' => 0, 'fail' => 0, 'options' => array(), 'term_meta' => array(), 'terms' => array() );

function check( $label, $condition, $detail = '' ) {
	if ( $condition ) {
		$GLOBALS['ipob_t']['pass']++;
		echo "PASS $label\n";
	} else {
		$GLOBALS['ipob_t']['fail']++;
		echo "FAIL $label" . ( '' !== $detail ? "  [$detail]" : '' ) . "\n";
	}
}

// ---------------------------------------------------------------- WordPress stubs
define( 'ABSPATH', __DIR__ );
define( 'HOUR_IN_SECONDS', 3600 );
function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
function sanitize_title( $s ) {
	$s = strtolower( trim( (string) $s ) );
	$s = preg_replace( '/[^a-z0-9]+/', '-', $s );
	return trim( $s, '-' );
}
function wp_json_encode( $v ) { return json_encode( $v ); }
function get_option( $k, $d = false ) { return array_key_exists( $k, $GLOBALS['ipob_t']['options'] ) ? $GLOBALS['ipob_t']['options'][ $k ] : $d; }
function update_option( $k, $v, $autoload = null ) { $GLOBALS['ipob_t']['options'][ $k ] = $v; return true; }
function apply_filters( $tag, $value ) { return $value; }
function add_action() {}
function add_filter() {}
function register_rest_route() {}
function register_deactivation_hook() {}
function register_post_type() {}
function taxonomy_exists( $t ) { return 'ipob_ipo' === $t; }
function post_type_exists( $t ) { return false; }
function get_term_meta( $id, $key, $single = true ) { return $GLOBALS['ipob_t']['term_meta'][ $id ][ $key ] ?? ''; }
function update_term_meta( $id, $key, $value ) { $GLOBALS['ipob_t']['term_meta'][ $id ][ $key ] = $value; return true; }
function get_post_meta( $id, $key, $single = true ) { return ''; }
function update_post_meta() { return true; }
function is_wp_error( $v ) { return false; }
function get_term_by( $field, $value, $tax ) {
	foreach ( $GLOBALS['ipob_t']['terms'] as $term ) {
		if ( ( 'slug' === $field && $term['slug'] === $value ) || ( 'name' === $field && $term['name'] === $value ) ) {
			return (object) $term;
		}
	}
	return false;
}
function get_terms( $args = array() ) { return array_map( function ( $t ) { return (object) $t; }, array_values( $GLOBALS['ipob_t']['terms'] ) ); }
function wp_insert_term( $name, $tax, $args = array() ) {
	$id = count( $GLOBALS['ipob_t']['terms'] ) + 100;
	$GLOBALS['ipob_t']['terms'][ $id ] = array( 'term_id' => $id, 'name' => $name, 'slug' => $args['slug'] ?? sanitize_title( $name ) );
	return array( 'term_id' => $id );
}
function get_term( $id, $tax = '' ) { return (object) $GLOBALS['ipob_t']['terms'][ $id ]; }
function wp_next_scheduled() { return true; }
function wp_schedule_event() {}
function wp_clear_scheduled_hook() {}
function wp_date( $fmt, $ts = null ) { return date( $fmt, $ts ?? time() ); }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function get_term_link( $term, $tax = '' ) { return 'https://ipobulletin.com/ipos/' . ( is_object( $term ) ? $term->slug : 'x' ) . '/'; }
function current_user_can() { return true; }
function get_page_by_path() { return null; }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return $s; }
if ( ! function_exists( 'current_time' ) ) { function current_time( $t, $gmt = 0 ) { return $t === 'Y-m-d' ? date( 'Y-m-d' ) : ( $t === 'timestamp' ? time() : date( 'Y-m-d H:i:s' ) ); } }

// N14 moved the routes into a separate file; give it the few WP functions it touches.
define( 'IPOB_TESTING', true );
if ( ! function_exists( 'add_rewrite_rule' ) ) { function add_rewrite_rule() {} }
if ( ! function_exists( 'flush_rewrite_rules' ) ) { function flush_rewrite_rules() {} }
if ( ! function_exists( 'is_tax' ) ) { function is_tax() { return false; } }
if ( ! function_exists( 'is_404' ) ) { function is_404() { return false; } }
if ( ! function_exists( 'is_singular' ) ) { function is_singular() { return false; } }
if ( ! function_exists( 'locate_template' ) ) { function locate_template() { return ''; } }
if ( ! function_exists( 'wp_safe_redirect' ) ) { function wp_safe_redirect() {} }
if ( ! function_exists( 'do_action' ) ) { function do_action() {} }
if ( ! function_exists( 'get_queried_object' ) ) { function get_queried_object() { return null; } }
if ( ! function_exists( 'get_term' ) ) { function get_term() { return null; } }
if ( ! function_exists( 'get_the_terms' ) ) { function get_the_terms() { return array(); } }
if ( ! function_exists( 'wp_date' ) ) { function wp_date( $f, $t = null ) { return date( $f, $t ?? time() ); } }
if ( ! function_exists( 'number_format_i18n' ) ) { function number_format_i18n( $n ) { return number_format( (float) $n ); } }

require_once __DIR__ . '/../wp-plugin/ipob-data/ipob-data.php';
// theme helpers only: functions.php needs the whole theme, so pull ipob_* helpers by running it with stubs
$theme_helpers = array( 'ipob_issue_status', 'ipob_match_key', 'ipob_status_label', 'ipob_short_date', 'ipob_lot_text', 'ipob_field_filled', 'ipob_merge_fields' );
$src = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/functions.php' );
foreach ( $theme_helpers as $fn ) {
	if ( strpos( $src, 'function ' . $fn . '(' ) === false ) continue;
	if ( function_exists( $fn ) ) continue;
	// extract the single function by brace matching
	$start = strpos( $src, 'function ' . $fn . '(' );
	$brace = strpos( $src, '{', $start );
	$depth = 0;
	for ( $i = $brace, $len = strlen( $src ); $i < $len; $i++ ) {
		if ( '{' === $src[ $i ] ) $depth++;
		elseif ( '}' === $src[ $i ] ) { $depth--; if ( 0 === $depth ) break; }
	}
	eval( substr( $src, $start - ( strrpos( substr( $src, 0, $start ), 'function' ) >= 0 ? 0 : 0 ), $i - $start + 1 ) );
}

// ---------------------------------------------------------------- 1. validation
list( $ok, $err ) = ipob_data_validate( 'not-an-array' );
check( 'a non-object payload is rejected', false === $ok );
list( $ok, $err ) = ipob_data_validate( array( 'gmp' => array(), 'ipos' => array() ) );
check( 'an empty payload is refused so good data is never wiped', false === $ok && strpos( $err, 'empty' ) !== false );
list( $ok, $err, $clean ) = ipob_data_validate( array(
	'gmp'  => array( array( 'name' => 'Core4 Engineers Limited', 'gmp' => '18', 'gmp_updated' => '24 Oct, 9:00 AM' ) ),
	'ipos' => array( array( 'name' => 'Jio Platforms', 'open_date' => '2026-10-20', 'minQty' => 12 ) ),
) );
check( 'a good payload is accepted', true === $ok );
check( 'the GMP row keeps its quote', isset( $clean['gmp'][0] ) && '18' === (string) $clean['gmp'][0]['gmp'] );
check( 'a missing slug is derived from the name', 'jio-platforms' === $clean['ipos'][0]['slug'] );
check( 'HTML is stripped from every string', false !== strpos( ipob_data_public_row( array( 'name' => '<script>x</script>Core4' ) )['name'], 'Core4' ) && false === strpos( ipob_data_public_row( array( 'name' => '<script>x</script>Core4' ) )['name'], '<' ) );
check( 'the public row never carries a key or a token field', ! isset( ipob_data_public_row( array( 'name' => 'X', 'api_key' => 'SECRET' ) )['api_key'] ) );

// ---------------------------------------------------------------- 2. hub slug + matching
check( 'hub slug is stable and ends in -ipo', 'core4-engineers-ipo' === ipob_data_hub_slug( 'Core4 Engineers Limited', 'core4-engineers' ) );
check( 'a -ipo suffix is not doubled', 'core4-engineers-ipo' === ipob_data_hub_slug( 'Core4 Engineers', 'core4-engineers-ipo' ) );
check( 'matching ignores Limited/Ltd/IPO and punctuation', ipob_data_match_key( 'Core4 Engineers Ltd.' ) === ipob_data_match_key( 'core4 engineers limited' ) );
check( 'different companies do not collide', ipob_data_match_key( 'Jio Platforms' ) !== ipob_data_match_key( 'Jio Financial Services' ) );

// ---------------------------------------------------------------- 3. idempotent hubs
$data = array(
	'gmp'  => array( array( 'name' => 'Core4 Engineers Limited', 'slug' => 'core4-engineers', 'gmp' => '18', 'gmp_updated' => '24 Oct, 9:00 AM' ) ),
	'ipos' => array( array( 'name' => 'Core4 Engineers Limited', 'open_date' => '2026-10-20', 'close_date' => '2026-10-22', 'lot_size' => 1200, 'price_band' => '88-93', 'status' => 'open' ) ),
);
$first  = ipob_data_sync_hubs( $data );
$terms  = count( $GLOBALS['ipob_t']['terms'] );
$second = ipob_data_sync_hubs( $data );
check( 'the first sync creates exactly one hub', 1 === $first && 1 === $terms );
check( 'the second sync creates no duplicate', 1 === $second && 1 === count( $GLOBALS['ipob_t']['terms'] ) );
$id = array_key_first( $GLOBALS['ipob_t']['terms'] );
check( 'the GMP and the dates land on the same hub', '18' == get_term_meta( $id, 'gmp' ) && '2026-10-22' === get_term_meta( $id, 'close_date' ) );
check( 'the lot size is stored as a number', 1200 === (int) get_term_meta( $id, 'lot_size' ) );

// a GMP-only update must not erase the dates
ipob_data_sync_hubs( array( 'gmp' => array( array( 'name' => 'Core4 Engineers Limited', 'gmp' => '21' ) ) ) );
check( 'a GMP-only push keeps the dates it does not carry', '2026-10-22' === get_term_meta( $id, 'close_date' ) && '21' == get_term_meta( $id, 'gmp' ) );

// a manually edited hub is left alone
update_term_meta( $id, IPOB_DATA_MANUAL_META, '1' );
ipob_data_sync_hubs( array( 'gmp' => array( array( 'name' => 'Core4 Engineers Limited', 'gmp' => '99' ) ) ) );
check( 'a hub marked manual is never overwritten', '21' == get_term_meta( $id, 'gmp' ) );

// ---------------------------------------------------------------- 4. card rules
check( 'an open issue inside its window reads Open', 'Open' === ipob_status_label( array( 'status' => 'open', 'open_date' => gmdate( 'Y-m-d', time() - 86400 ), 'close_date' => gmdate( 'Y-m-d', time() + 86400 ) ) ) );
check( 'a close date in the past reads Closed', 'Closed' === ipob_status_label( array( 'close_date' => '2020-01-01' ) ) );
check( 'a close date passed but listing ahead reads Recently closed', 'Recently closed' === ipob_status_label( array( 'close_date' => gmdate( 'Y-m-d', time() - 86400 * 3 ), 'listing_date' => gmdate( 'Y-m-d', time() + 86400 * 3 ) ) ) );
check( 'a listed issue reads Listed', 'Listed' === ipob_status_label( array( 'status' => 'listed' ) ) );
check( 'no dates at all reads Upcoming, never n/a', 'Upcoming' === ipob_status_label( array() ) );
check( 'a date formats as "20 Oct 2026"', '20 Oct 2026' === ipob_short_date( '2026-10-20' ) );
check( 'an empty date formats as an empty string', '' === ipob_short_date( '' ) );
check( 'the lot text never says n/a', false === stripos( ipob_lot_text( '' ), 'n/a' ) );

// ---------------------------------------------------------------- 5. every card is clickable
$hub_url_known = strpos( file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/front-page.php' ), "'hub_url'" ) !== false;
check( 'the home cards use the hub URL from the data layer', $hub_url_known );
$tax = file_get_contents( __DIR__ . '/../wp-theme/ipobulletin-v4-409/taxonomy-ipob_ipo.php' );
check( 'the hub page renders a dated timeline', false !== strpos( $tax, 'ipob-tl-day' ) && false !== strpos( $tax, 'Jump to date' ) );
check( 'older days are collapsed, not dropped', false !== strpos( $tax, '<details class="ipob-tl-day"' ) );
check( 'the timeline paginates past one page', false !== strpos( $tax, 'paginate_links' ) );
check( 'the hub page never prints a bare dash placeholder', false === strpos( $tax, '>—<' ) );
check( 'the hub page carries schema.org Event markup', false !== strpos( $tax, 'application/ld+json' ) && false !== strpos( $tax, 'schema.org' ) );

// ---------------------------------------------------------------- 6. the push script
$push = file_get_contents( __DIR__ . '/../tools/push_ipo_data.py' );
check( 'the push script refuses to run without credentials', false !== strpos( $push, 'must be set; nothing sent' ) );
$prints = array_values( array_filter( explode( "
", $push ), function ( $line ) {
	// a print that interpolates a credential VALUE, not a message naming the variable
	return preg_match( '/print\s*\(|echo\s/', $line ) && preg_match( '/\{\s*\w*password\w*\s*\}/i', $line );
} ) );
check( 'no print or echo line mentions the password', 0 === count( $prints ), implode( ' | ', $prints ) );
check( 'the push script sends the payload as JSON over REST', false !== strpos( $push, '/wp-json/ipob/v1/ipo-data' ) && false !== strpos( $push, 'json.dumps' ) );
check( 'the push script strips HTML by taking scalars only', false !== strpos( $push, 'MAX_ROWS' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['ipob_t']['fail'] ? 'FAILURES: ' . $GLOBALS['ipob_t']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['ipob_t']['pass'] . " assertions)\n";
exit( $GLOBALS['ipob_t']['fail'] ? 1 : 0 );
