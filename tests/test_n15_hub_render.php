<?php
/**
 * N15 §0.5: render the real hub template and check the markup it produces.
 *
 * This is the visual proof we can run on this machine: `taxonomy-ipob_ipo.php` is included with a fake term,
 * its output is captured, and every section id, tab anchor and conditional rule is asserted against that HTML.
 *
 *     php tests/test_n15_hub_render.php
 */
error_reporting( E_ALL );
$GLOBALS['r'] = array( 'pass' => 0, 'fail' => 0, 'meta' => array(), 'html' => '' );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['r']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['r']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
define( 'HOUR_IN_SECONDS', 3600 );

// ---- the minimum WordPress a hub page touches
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return (string) $s; }
function esc_url_raw( $s ) { return (string) $s; }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function get_term_link( $t, $tax = '' ) { return 'https://ipobulletin.com/ipo/core4-engineers-ipo/'; }
function wp_date( $f, $ts = null ) { return date( $f, $ts ?? time() ); }
function get_option( $k, $d = false ) { return $d; }
if ( ! function_exists( 'current_time' ) ) { function current_time( $t, $gmt = 0 ) { return $t === 'Y-m-d' ? date( 'Y-m-d' ) : ( $t === 'timestamp' ? time() : date( 'Y-m-d H:i:s' ) ); } }
function update_option() { return true; }
function add_action() {} function add_filter() {} function do_action() {} function apply_filters( $t, $v ) { return $v; }
function register_rest_route() {} function register_post_type() {} function taxonomy_exists( $t ) { return 'ipob_ipo' === $t; }
function post_type_exists() { return false; }
function is_wp_error() { return false; }
function wp_json_encode( $v ) { return json_encode( $v ); }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function sanitize_text_field( $s ) { return trim( strip_tags( (string) $s ) ); }
function number_format_i18n( $n ) { return number_format( (float) $n ); }
function wp_kses_post( $s ) { return $s; }
function wpautop( $s ) { return '<p>' . $s . '</p>'; }
function wp_trim_words( $s, $n = 20 ) { return implode( ' ', array_slice( preg_split( '/\s+/', trim( $s ) ), 0, $n ) ); }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function get_post_meta() { return ''; }
function update_post_meta() { return true; }
function get_the_terms() { return array(); }
function get_the_ID() { return 0; }
function get_the_date( $f = '', $p = null ) { return date( $f ?: 'Y-m-d', $p ? strtotime( $p->post_date ) : time() ); }
function get_permalink( $p = null ) { return 'https://ipobulletin.com/2026/10/core4-opens/'; }
function get_the_title( $p = null ) { return 'Core4 Engineers IPO opens at Rs 88-93'; }
function get_queried_object() { return (object) array( 'term_id' => 42, 'name' => 'Core4 Engineers', 'taxonomy' => 'ipob_ipo', 'description' => '', 'slug' => 'core4-engineers-ipo', 'count' => 3 ); }
function is_tax( $t = '' ) { return true; }
function is_singular() { return false; }
function get_query_var( $v ) { return 1; }
function paginate_links( $a = array() ) { return '<span class="page-numbers">1</span>'; }
function comments_template() { echo '<!-- comments -->'; }
function get_header() { echo '<!-- header -->'; }
function get_footer() { echo '<!-- footer -->'; }
function get_term_meta( $id, $key, $single = true ) { return $GLOBALS['r']['meta'][ $key ] ?? ''; }
function update_term_meta() { return true; }
function get_term( $id, $tax = '' ) { return get_queried_object(); }
function is_tax_ok() {}

class WP_Query {
	public $posts = array();
	public $found_posts = 0;
	public function __construct( $args = array() ) {
		$day = array( '2026-10-24', '2026-10-24', '2026-10-22' );
		foreach ( $day as $i => $d ) {
			$this->posts[] = (object) array(
				'ID' => 900 + $i,
				'post_excerpt' => 'Update ' . ( $i + 1 ) . ' about the issue.',
				'post_content' => 'Update ' . ( $i + 1 ) . ' about the issue.',
				'post_date' => $d . ' 09:00:00',
				'post_title' => 'Update ' . ( $i + 1 ),
			);
		}
		$this->found_posts = 40;   // more than one page of 30
	}
	public function have_posts() { return (bool) $this->posts; }
}
function wp_reset_postdata() {}

class IPOB_Data {
	public static function get_merged_snapshot() {
		return array( array(
			'name' => 'Core4 Engineers Limited', 'slug' => 'core4-engineers', 'board' => 'mainboard', 'status' => 'open',
			'price_band' => '88-93', 'lot_size' => 1200, 'issue_size' => 'Rs 111.6 Cr',
			'open_date' => '2026-10-22', 'close_date' => '2026-10-26', 'listing_date' => '2026-10-30',
			'gmp' => '18', 'gmp_updated' => '24 Oct, 09:00 AM', 'subscription' => 3.42,
		) );
	}
}
function ipob_format_subscription( $v ) { return number_format( (float) $v, 2 ) . 'x'; }
function ipob_data_hub_meta( $type, $id, $key, $default = '' ) { return get_term_meta( $id, $key ); }
function ipob_match_key( $n ) {
	$s = strtolower( (string) $n );
	$s = preg_replace( '/\b(limited|ltd|ipo|private|pvt|the|sme)\b/', ' ', $s );
	return trim( preg_replace( '/[^a-z0-9]+/', ' ', $s ) );
}
function ipob_short_date( $iso ) { $ts = strtotime( (string) $iso ); return $ts ? date( 'j M Y', $ts ) : ''; }
function ipob_status_label( $row ) { return in_array( strtolower( (string) ( $row['status'] ?? '' ) ), array( 'open', 'bidding', 'live' ), true ) ? 'Open' : 'Upcoming'; }
function ipob_lot_text( $lot ) { return (int) $lot > 0 ? number_format( (int) $lot ) . ' Shares' : 'To be announced'; }
function ipob_format_issue_size( $s ) { return (string) $s; }
function ipob_format_gmp_time( $s ) { return (string) $s; }
function ipob_hub_link_html( $name, $slug = '' ) { return '<a href="https://ipobulletin.com/ipo/' . $slug . '/">' . htmlspecialchars($name, ENT_QUOTES) . '</a>'; }

// ---- render, with no content
ob_start();
include __DIR__ . '/../wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php';
$bare = ob_get_clean();

// ---- render, with every optional block filled
$GLOBALS['r']['meta'] = array(
	'brief'       => 'Core4 Engineers designs and builds power transmission towers for state utilities. Its order book covers 14 states.',
	'brief_updated' => '2026-10-24',
	'financials'  => json_encode( array( 'columns' => array( 'Year', 'Revenue', 'PAT' ), 'rows' => array( array( 'FY24', '412 Cr', '31 Cr' ), array( 'FY23', '355 Cr', '24 Cr' ) ) ) ),
	'objects'     => json_encode( array( 'Capacity expansion at two plants', 'Working capital', 'General corporate purposes' ) ),
	'reservation' => json_encode( array( 'QIB' => '50%', 'NII' => '15%', 'Retail' => '35%' ) ),
	'documents'   => json_encode( array( 'RHP' => 'https://www.sebi.gov.in/rhp-core4.pdf', 'BSE notice' => 'https://www.bseindia.com/notice' ) ),
	'milestones'  => json_encode( array( array( 'date' => '2026-09-02', 'label' => 'DRHP filed with SEBI' ), array( 'date' => '2026-10-18', 'label' => 'RHP filed' ) ) ),
	'logo_url'    => 'https://ipobulletin.com/wp-content/uploads/core4.png',
	'logo_source' => 'https://core4.example/investors',
);
ob_start();
include __DIR__ . '/../wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php';
$full = ob_get_clean();

// ---- assertions: the tab bar and every section anchor exist
foreach ( array( 'facts', 'timeline', 'gmp', 'subscription', 'documents', 'allotment', 'news', 'calculator' ) as $id ) {
	check( "the page has id=\"$id\"", false !== strpos( $bare, 'id="' . $id . '"' ) || false !== strpos( $full, 'id="' . $id . '"' ) );
	check( "the tab bar links to #$id", false !== strpos( $bare, 'href="#' . $id . '"' ) );
}

// ---- key facts come from the live row, not from "To be announced"
check( 'the price band is printed', false !== strpos( $bare, '88-93' ) );
check( 'the lot size is printed as 1200 Shares', false !== strpos( $bare, '1,200 Shares' ) );
check( 'the GMP is printed with its source time', false !== strpos( $bare, '₹18' ) && false !== strpos( $bare, 'Updated 24 Oct, 09:00 AM' ) );
check( 'the subscription is printed', false !== strpos( $bare, '3.42x' ) );
check( 'the H1 names the company and the page type', false !== strpos( $bare, 'Core4 Engineers IPO: Dates, Price Band' ) );
check( 'the status chip is rendered', false !== strpos( $bare, 'ipob-status-pill' ) );

// ---- empty data hides entire sections instead of printing blank boxes
check( 'no brief => no About section', false === strpos( $bare, 'About Core4 Engineers' ) );
check( 'no financials => no financials table', false === strpos( $bare, 'Financials (restated)' ) );
check( 'no documents => no documents section', false === strpos( $bare, '<section class="hero-card" id="documents"' ) );
check( 'no milestones => no milestones block', false === strpos( $bare, 'Milestones' ) );
check( 'no logo => initials badge instead', false !== strpos( $bare, 'ipob-initials' ) );
check( 'no logo => no external image request', false === strpos( $bare, '<img src="https://' ) || false !== strpos( $bare, 'logo-full' ) );

// ---- filled data renders each section, with its source line
check( 'brief renders when present', false !== strpos( $full, 'About Core4 Engineers' ) );
check( 'brief carries "Updated on"', false !== strpos( $full, 'Updated on 24 Oct 2026' ) );
check( 'financials render with "Source: RHP"', false !== strpos( $full, 'Financials (restated)' ) && false !== strpos( $full, 'Source: RHP' ) );
check( 'objects render', false !== strpos( $full, 'Capacity expansion at two plants' ) );
check( 'reservation renders', false !== strpos( $full, 'QIB: 50%' ) );
check( 'documents render as official links', false !== strpos( $full, 'www.sebi.gov.in/rhp-core4.pdf' ) );
check( 'document links are nofollow noopener', false !== strpos( $full, 'rel="nofollow noopener"' ) );
check( 'milestones join the timeline', false !== strpos( $full, 'DRHP filed with SEBI' ) );
check( 'the logo renders with alt text', false !== strpos( $full, 'alt="Core4 Engineers logo"' ) );
check( 'the logo source is credited', false !== strpos( $full, 'Logo: company source' ) );

// ---- timeline structure
check( 'the latest update card is rendered', false !== strpos( $bare, 'Latest update' ) );
check( 'older days are collapsed in <details>', false !== strpos( $bare, '<details class="ipob-tl-day"' ) );
check( 'the jump list is rendered', false !== strpos( $bare, 'Jump to date' ) );
check( 'pagination is rendered past one page', false !== strpos( $bare, 'page-numbers' ) );

// ---- SEO blocks
check( 'Event JSON-LD is printed', false !== strpos( $bare, '"@type":"Event"' ) );
check( 'the page prints no bare dash placeholder', false === strpos( $bare, '>—<' ) );
check( 'the disclaimer is printed', false !== strpos( $bare, 'not investment advice' ) );
check( 'the page is under the 150 KB budget', strlen( $bare ) < 150000, strlen( $bare ) . ' bytes' );
$scripts = substr_count( $bare, '<script' );
check( 'fewer than 20 scripts on the page', $scripts < 20, $scripts . ' scripts' );

echo "\n" . str_repeat( '-', 60 ) . "\n";
printf( "rendered bare: %d bytes, filled: %d bytes\n", strlen( $bare ), strlen( $full ) );
echo ( $GLOBALS['r']['fail'] ? 'FAILURES: ' . $GLOBALS['r']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['r']['pass'] . " assertions)\n";
exit( $GLOBALS['r']['fail'] ? 1 : 0 );
