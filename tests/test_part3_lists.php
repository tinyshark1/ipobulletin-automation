<?php
/**
 * N22 Part 3 (§3.5): fixed-clock fixture — upcoming, open, closed 2d ago, listed.
 * Tests: ipob_issue_status classification, ipob_editor_intro stale-block strip,
 * ipob_fallback_closed_listed, ipob_cache_headers, ipob_purge_cache_on_feed_refresh.
 *
 * Functions are extracted from the real functions.php via string search
 * so the test exercises the actual implementation, not a copy.
 *
 *     php tests/test_part3_lists.php
 */
error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'WEEK_IN_SECONDS', 604800 );
define( 'DAY_IN_SECONDS', 86400 );

// ---- fixed clock: Asia/Kolkata, 24 Oct 2026 (closed 2 days ago = 22 Oct) ----
$GLOBALS['FIXED_TODAY'] = '2026-10-24';

// ---- WordPress function stubs ----
function current_time( $c = '' ) { return 'Y-m-d' === $c ? $GLOBALS['FIXED_TODAY'] : date( $c ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return (string) $s; }
function esc_url_raw( $s ) { return (string) $s; }
function sanitize_title( $s ) { return trim( preg_replace( '/[^a-z0-9]+/', '-', strtolower( (string) $s ) ), '-' ); }
function apply_filters( $t, $v ) { return $v; }
function add_action() {}
function add_filter() {}
function do_action() {}
function remove_action() {}
function remove_filter() {}
function get_option( $k, $d = false ) { return $GLOBALS['WP_OPTIONS'][ $k ] ?? $d; }
function update_option() { return true; }
function _x() {} function __() {} function _e() {} function _n() {}
function is_wp_error() { return false; }
function wp_kses_post( $s ) { return $s; }
function wpautop( $s ) { return $s; }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function wp_strip_all_tags( $s ) { return strip_tags((string)$s); }
function wp_json_encode( $v ) { return json_encode( $v ); }
function get_template_directory() { return dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409'; }
function get_template_directory_uri() { return 'https://ipobulletin.com'; }
function get_stylesheet_directory() { return get_template_directory(); }
function get_header() {}
function get_footer() {}
function have_posts() { return false; }
function the_post() {}
function get_post( $id ) { return null; }
function get_post_meta() { return array(); }
function get_post_thumbnail_id( $id ) { return 0; }
function has_post_thumbnail( $id ) { return false; }
function get_queried_object() { return (object) array(); }
function get_query_var( $v ) { return ''; }
function is_tax( $t = '' ) { return true; }
function is_singular() { return false; }
function is_page( $p = '' ) { return true; }
function is_home() { return false; }
function is_front_page() { return false; }
function is_admin() { return false; }
function is_feed() { return false; }
function is_search() { return false; }
function is_404() { return false; }
function is_single() { return false; }
function is_category() { return false; }
function post_type_exists() { return false; }
function taxonomy_exists( $t ) { return 'ipob_ipo' === $t; }
function get_page_by_path() { return null; }
function get_page_by_title() { return null; }
function get_terms( $a ) { return $GLOBALS['MOCK_TERMS'] ?? array(); }
function get_term( $id, $tax = '' ) { return (object) array( 'term_id' => $id, 'name' => 'Test', 'slug' => 'test', 'taxonomy' => $tax ); }
function get_term_meta( $id, $key = '', $single = true ) {
	$all = $GLOBALS['TERM_META'][ $id ] ?? array();
	if ( '' === $key ) {
		return $all;  // WP returns array of all keys when no key given
	}
	$val = $all[ $key ] ?? null;
	if ( null === $val ) return '';
	if ( is_array( $val ) ) return $single ? ($val[0] ?? '') : $val;
	return $val;
}
function get_term_link( $term ) { return 'https://ipobulletin.com/test'; }
function update_term_meta() { return true; }
function get_term_by() { return false; }
function get_the_terms() { return array(); }
function get_the_ID() { return 0; }
function get_the_title() { return ''; }
function get_permalink() { return 'https://ipobulletin.com/test'; }
function get_the_date() { return '2026-10-24'; }
function get_the_excerpt() { return ''; }
function wp_enqueue_style() {}
function wp_enqueue_script() {}
function wp_enqueue_script_module() {}
function get_site_url() { return 'https://ipobulletin.com'; }
function home_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function site_url( $p = '' ) { return 'https://ipobulletin.com' . $p; }
function admin_url( $p = '' ) { return 'https://ipobulletin.com/wp-admin' . $p; }
function includes_url( $p = '' ) { return 'https://ipobulletin.com/wp-includes' . $p; }
function get_upload_dir() { return array( 'path' => '/x', 'url' => 'https://ipobulletin.com/wp-content/uploads' ); }
function wp_upload_dir() { return get_upload_dir(); }
function get_transient() { return false; }
function set_transient() { return true; }
function delete_transient() {}
function get_post_type() { return 'page'; }
function count_user_posts() { return 0; }
function wp_count_posts() { return (object) array( 'publish' => 0 ); }
function get_userdata() { return null; }
function wp_get_current_user() { return null; }
function is_user_logged_in() { return false; }
function current_user_can() { return false; }
function wp_redirect() {}
function wp_safe_redirect() {}
function status_header() {}
function do_shortcode() { return ''; }
function register_post_type() {}
function register_taxonomy() {}
function register_sidebar() {}
function register_nav_menus() {}
function add_rewrite_rule() {}
function add_rewrite_endpoint() {}
function flush_rewrite_rules() {}
function add_theme_support() {}
function add_post_type_support() {}
function the_permalink() {}
function the_title() {}
function the_ID() {}
function wp_get_attachment_url() { return ''; }
function wp_get_attachment_image() { return ''; }
function wp_get_attachment_image_src() { return array( '', 0, 0 ); }
function get_posts() { return array(); }
function get_pages() { return array(); }
function wp_insert_post() { return 0; }
function has_action() { return false; }
function has_filter() { return false; }
function wp_list_pluck() { return array(); }
function maybe_serialize() { return ''; }
function maybe_unserialize() { return ''; }
function absint( $v ) { return abs( (int) $v ); }
function apply_filters_ref_array() { return ''; }
function wp_kses() { return ''; }
function wp_kses_data() { return ''; }
function wp_remote_get() { return new class { public function get_body() { return '[]'; } }; }
function wp_remote_retrieve_body( $r ) { return '[]'; }
function wp_remote_retrieve_response_code( $r ) { return 404; }
function get_site_transient() { return false; }
function set_site_transient() { return true; }
function delete_site_transient() {}
function wp_schedule_single_event() {}
function wp_next_scheduled() { return false; }
function get_site_option() { return false; }
function update_site_option() { return true; }
function get_bloginfo() { return 'IPO Bulletin'; }
function is_email() { return true; }
function sanitize_email() { return ''; }
function sanitize_text_field() { return ''; }
function sanitize_textarea_field() { return ''; }
function wp_verify_nonce() { return true; }
function wp_unslash( $s ) { return $s; }
function add_query_arg() { return ''; }
function wp_mail() { return true; }
function wp_send_json_success() { exit; }
function wp_send_json_error() { exit; }
function wp_get_referer() { return false; }
function wp_create_nonce() { return 'nonce'; }
function locate_template() { return null; }
function get_category_link( $id ) { return 'https://ipobulletin.com/test'; }
function get_the_category() { return array(); }
function get_comments() { return array(); }
function wp_delete_comment() { return true; }
function human_time_diff( $a, $b ) { return '2 days'; }
function in_the_loop() { return false; }
function is_main_query() { return true; }
function comment_ID() {}
function comment_class() {}
function comment_text() {}
function comment_reply_link() {}
function get_comment_author( $c ) { return ''; }
function get_comment_time( $f ) { return 0; }
function wp_parse_url( $url, $comp = false ) { return parse_url( $url, $comp ); }
function number_format_i18n( $n, $d = 0 ) { return number_format( $n, $d ); }
function wp_date( $f, $ts = null, $tz = null ) { return date( $f, $ts ?: time() ); }
function wp_timezone() { return null; }
function attachment_url_to_postid( $u ) { return 0; }
function get_the_post_thumbnail() { return ''; }
function get_search_query() { return ''; }
function add_shortcode() {}
function is_active_sidebar() { return false; }
function wp_get_attachment_image_srcset() { return ''; }
function wp_get_attachment_image_sizes() { return ''; }
function get_queried_object_id() { return 0; }
function get_edit_user_link() { return ''; }
function wp_is_mobile() { return false; }
function get_current_blog_id() { return 1; }
function ms_is_switched() { return false; }
function get_the_modified_date() { return '2026-10-24'; }
function get_the_modified_time() { return '09:30'; }
function get_the_time() { return '09:30'; }
function the_time() {}
function the_date() {}
function the_modified_date() {}
function get_boundary() { return ''; }
function the_category() {}
function the_tags() {}
function the_meta() {}
function get_post_custom() { return array(); }
function get_post_custom_keys() { return array(); }
function get_post_custom_values() { return array(); }
function get_adjacent_post() { return null; }
function the_title_attribute() {}
function single_post_title() { return ''; }
function single_cat_title() { return ''; }
function single_tag_title() { return ''; }
function single_month_title() { return ''; }
function post_type_archive_title() { return ''; }
function the_archive_title() { return ''; }
function the_archive_description() { return ''; }
function get_the_archive_title() { return ''; }
function get_the_archive_description() { return ''; }
function the_custom_logo() {}
function get_custom_logo() { return ''; }
function has_custom_logo() { return false; }
function the_site_title() { return ''; }
function get_site_icon() { return ''; }
function has_site_icon() { return false; }
function the_site_favicon() {}
function the_title_rss() {}
function the_content_rss() {}
function the_excerpt_rss() {}
function the_guid() {}
function get_the_guid() { return ''; }
function the_category_rss() { return ''; }
function the_tags_rss() { return ''; }
function the_taxonomy_rss() { return array(); }
function remove_role() {}
function get_role() { return null; }
function add_role() {}
function get_avatar() { return ''; }

// ---- extract one function definition from functions.php via string search ----
function extract_fn( $filename, $funcname ) {
	$src = file_get_contents( $filename );
	$pos = strpos( $src, 'function ' . $funcname . '(' );
	if ( false === $pos ) return '';
	$start = $pos;
	$sig_start = strpos( $src, '(', $pos );
	$brace_pos = strpos( $src, '{', $sig_start );
	if ( false === $brace_pos ) return '';
	$depth = 1;
	$i = $brace_pos + 1;
	$len = strlen( $src );
	while ( $i < $len && $depth > 0 ) {
		$ch = $src[$i];
		if ( '{' === $ch ) $depth++;
		if ( '}' === $ch ) $depth--;
		$i++;
	}
	return substr( $src, $start, $i - $start );
}

$themeDir = get_template_directory();
$src = $themeDir . '/functions.php';

$extracted = 0;
foreach ( array(
	'ipob_match_key',           // ipob_hub_url depends on this
	'ipob_hub_url',
	'ipob_issue_status',
	'ipob_editor_intro',
	'ipob_fallback_closed_listed',
	'ipob_cache_headers',
	'ipob_purge_cache_on_feed_refresh',
	'ipob_field_filled',
	'ipob_merge_fields',
	'ipob_gmp_history',
) as $fn ) {
	$code = extract_fn( $src, $fn );
	if ( $code !== '' && ! function_exists( $fn ) ) {
		eval( $code );
		$extracted++;
	}
}

$r = array( 'pass' => 0, 'fail' => 0 );
function check( $label, $cond, $detail = '' ) {
	if ( $cond ) { $GLOBALS['r']['pass']++; echo "PASS $label\n"; }
	else { $GLOBALS['r']['fail']++; echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n"; }
}

check( 'extracted all 10 target functions', $extracted === 10, "got $extracted" );

// ---- fixture data: today = 2026-10-24 ----
$open = array( 'name' => 'OpenCo', 'symbol' => 'OPEN', 'status' => 'open',
	'open_date' => '2026-10-22', 'close_date' => '2026-10-27', 'listing_date' => '2026-10-30',
	'price_band' => '100-110', 'issue_size' => 'Rs 100 Cr', 'lot_size' => 100, 'board' => 'mainboard' );

$upcoming = array( 'name' => 'FutureCo', 'symbol' => 'FUT', 'status' => 'upcoming',
	'open_date' => '2026-10-28', 'close_date' => '2026-11-01', 'listing_date' => '2026-11-05',
	'price_band' => '50-55', 'issue_size' => 'Rs 50 Cr', 'lot_size' => 200, 'board' => 'mainboard' );

// Closed 2 days ago (22 Oct), listing on 26 Oct — within 30-day window
$closed = array( 'name' => 'ClosedCo', 'symbol' => 'CLOS', 'status' => 'closed',
	'open_date' => '2026-10-18', 'close_date' => '2026-10-22', 'listing_date' => '2026-10-26',
	'price_band' => '80-85', 'issue_size' => 'Rs 80 Cr', 'lot_size' => 150, 'board' => 'mainboard' );

// Listed 5 days ago (19 Oct) — within 30-day window -> Recently listed
$listed = array( 'name' => 'ListedCo', 'symbol' => 'LIST', 'status' => 'listed',
	'open_date' => '2026-10-10', 'close_date' => '2026-10-15', 'listing_date' => '2026-10-19',
	'price_band' => '120-125', 'issue_size' => 'Rs 120 Cr', 'lot_size' => 400, 'board' => 'mainboard' );

// ---- 3.1: status classification with fixed clock ----
check( 'open issue is Open', 'Open' === ipob_issue_status( $open ) );
check( 'upcoming issue is Upcoming', 'Upcoming' === ipob_issue_status( $upcoming ) );
check( 'closed 2d ago is Recently closed', 'Recently closed' === ipob_issue_status( $closed ) );
check( 'listed 5d ago is Recently listed', 'Recently listed' === ipob_issue_status( $listed ) );

// ---- 3.2: stale-block strip ----
$stale_html = '<div class="ipob-kpi-grid"><div class="ipob-kpi-card"><span>Open: 3 Issues</span></div></div><p class="ipob-data-asof">Data as of 24 Oct 2026 - Source: test</p><table><tr><td>old</td></tr></table><p>Some intro text.</p>';
$stripped = ipob_editor_intro( $stale_html );
check( 'stale KPI cards removed', false === strpos( $stripped, 'ipob-kpi' ) );
check( 'stale as-of removed', false === strpos( $stripped, 'Data as of' ) );
check( 'stale table removed', false === strpos( $stripped, '<table>' ) );
check( 'intro prose kept', false !== strpos( $stripped, 'Some intro text' ) );

// N24: static count/date paragraphs are stripped too
$static_html = '<p>Active bidding today (25 Oct 2026) 4 Issues Confirmed Oct 2026 schedule</p><p>Correct intro text stays.</p>';
$stripped_static = ipob_editor_intro( $static_html );
check( 'static count+date paragraph stripped', false === strpos( $stripped_static, 'Active bidding today' ) );
check( 'static count removed from stripped', false === strpos( $stripped_static, '4 Issues' ) );
check( 'static date sentence stripped', false === strpos( $stripped_static, 'Confirmed Oct 2026' ) );
check( 'real intro text kept after static strip', false !== strpos( $stripped_static, 'Correct intro text stays' ) );

// N25 Part 0a: complex HTML with inner tags, opening next, section headers, builder containers
$complex_stale_html = '<div class="ipob-open-ipos-container">'
	. '<p class="lead">Active bidding today (25 Oct 2026) <strong>4 Issues</strong> Confirmed Oct 2026 schedule</p>'
	. '<h2 class="ipob-sec-heading">2. Opening Next — Confirmed Upcoming IPOs</h2>'
	. '<p>Exchange-announced IPOs with confirmed bidding dates. Also confirmed issues <strong>opening next</strong> , for bidding.</p>'
	. '<div class="table-responsive-wrapper"><table><tr><td>old row</td></tr></table></div>'
	. '</div>'
	. '<p>Clean editorial commentary that must remain visible to investors.</p>';
$complex_stripped = ipob_editor_intro( $complex_stale_html );
check( 'complex active bidding with strong tag stripped', false === strpos( $complex_stripped, 'Active bidding today' ) );
check( 'complex 4 issues inside strong stripped', false === strpos( $complex_stripped, '4 Issues' ) );
check( 'confirmed Oct 2026 schedule stripped', false === strpos( $complex_stripped, 'Confirmed Oct 2026 schedule' ) );
check( 'opening next header stripped', false === strpos( $complex_stripped, 'Opening Next' ) );
check( 'opening next sentence stripped', false === strpos( $complex_stripped, 'opening next' ) );
check( 'builder container stripped', false === strpos( $complex_stripped, 'ipob-open-ipos-container' ) );
check( 'clean editorial prose preserved in complex input', false !== strpos( $complex_stripped, 'Clean editorial commentary that must remain visible' ) );

// Bare string strip check (when not wrapped in standard p tag)
$bare_stale = '<div>Active bidding today (25 Oct 2026) 4 Issues Confirmed Oct 2026 schedule</div><span>confirmed issues opening next ,</span><p>Valid text</p>';
$bare_stripped = ipob_editor_intro( $bare_stale );
check( 'bare active bidding stripped', false === strpos( $bare_stripped, 'Active bidding today' ) );
check( 'bare confirmed issues opening next stripped', false === strpos( $bare_stripped, 'confirmed issues opening next' ) );
check( 'valid text preserved in bare check', false !== strpos( $bare_stripped, 'Valid text' ) );

// ---- 3.3: closed/listed appear in filtered results ----
$snapshot = array( $open, $upcoming, $closed, $listed );
$closed_rows = array_values( array_filter( $snapshot, function( $r ) {
	return 'Recently closed' === ipob_issue_status( $r );
} ) );
$listed_rows = array_values( array_filter( $snapshot, function( $r ) {
	return in_array( ipob_issue_status( $r ), array( 'Listed', 'Recently listed' ), true );
} ) );
check( 'closed 2d ago in recently-closed filtered list', count( $closed_rows ) === 1 && 'ClosedCo' === $closed_rows[0]['name'] );
check( 'listed 5d ago in listed filtered list', count( $listed_rows ) === 1 && 'ListedCo' === $listed_rows[0]['name'] );

// ---- 3.4: cache header + purge function exists ----
check( 'cache headers function exists', function_exists( 'ipob_cache_headers' ) );
check( 'feed refresh purge function exists', function_exists( 'ipob_purge_cache_on_feed_refresh' ) );
check( 'fallback function exists', function_exists( 'ipob_fallback_closed_listed' ) );
check( 'field_filled function exists', function_exists( 'ipob_field_filled' ) );
check( 'merge_fields function exists', function_exists( 'ipob_merge_fields' ) );

// ---- 3.5: ipob_field_filled / ipob_merge_fields (MASTER Part 0b) ----
check( 'field_filled rejects empty string', false === ipob_field_filled( '' ) );
check( 'field_filled rejects null', false === ipob_field_filled( null ) );
check( 'field_filled rejects zero string', false === ipob_field_filled( '0' ) );
check( 'field_filled accepts real string', true === ipob_field_filled( 'Rs 100 Cr' ) );
check( 'field_filled rejects 0.0', false === ipob_field_filled( 0.0 ) );
check( 'merge_fields keeps existing filled over empty', 'kept' === ipob_merge_fields( array( 'x' => 'kept' ), array( 'x' => '' ), array( 'x' ) )['x'] );
check( 'merge_fields fills empty with incoming', 'filled' === ipob_merge_fields( array( 'x' => '' ), array( 'x' => 'filled' ), array( 'x' ) )['x'] );

// ---- 3.6: fallback_closed_listed with mock terms ----
$GLOBALS['MOCK_TERMS'] = array();
$GLOBALS['TERM_META'] = array();
// Term 1: closed 10 days ago (within 30-day window), listing on 26 Oct (within 30-day window)
$GLOBALS['TERM_META'][1] = array(
	'close_date'   => array( '2026-10-14' ),
	'listing_date' => array( '2026-10-26' ),
	'symbol'       => array( 'FB1' ),
	'board'        => array( 'mainboard' ),
	'price_band'   => array( '100-110' ),
	'issue_size'   => array( 'Rs 100 Cr' ),
	'lot_size'     => array( '150' ),
);
$GLOBALS['MOCK_TERMS'] = array(
	(object) array( 'term_id' => 1, 'name' => 'FallbackCo', 'slug' => 'fallback-co', 'taxonomy' => 'ipob_ipo' ),
);
$result = ipob_fallback_closed_listed( array() );
check( 'fallback adds rows from term meta', count( $result ) >= 1 );
check( 'fallback row has correct name', isset( $result[0]['name'] ) && 'FallbackCo' === $result[0]['name'] );
check( 'fallback row 0 is recently closed', isset( $result[0]['status_label'] ) && 'Recently closed' === $result[0]['status_label'] );

// ---- 3.7: fallback returns original when both present ----
$with_both = array(
	array( 'status_label' => 'Recently closed' ),
	array( 'status_label' => 'Listed' ),
);
$unchanged = ipob_fallback_closed_listed( $with_both );
check( 'fallback returns original when both present', count( $unchanged ) === 2 );

// ---- 3.8: N26 Stale closed rows (>10 days without listing date is Closed) ----
$stale_row = array(
	'name' => 'StaleCo',
	'open_date' => '2026-10-01',
	'close_date' => '2026-10-09',
	'listing_date' => '',
	'status' => 'closed',
);
check( 'closed >10 days with no listing date is Closed', 'Closed' === ipob_issue_status( $stale_row ) );

$recent_closed_row = array(
	'name' => 'RecentCo',
	'open_date' => '2026-10-15',
	'close_date' => date( 'Y-m-d', strtotime( $GLOBALS['FIXED_TODAY'] . ' -5 days' ) ),
	'listing_date' => '',
	'status' => 'closed',
);
check( 'closed <=10 days with no listing date is Recently closed', 'Recently closed' === ipob_issue_status( $recent_closed_row ) );

// ---- 3.9: N26 GMP history zero quote filtering ----
$GLOBALS['WP_OPTIONS']['ipob_gmp_history'] = array(
	'core4-engineers' => array(
		array( 'date' => '2026-10-24', 'gmp' => 0 ),
		array( 'date' => '2026-10-25', 'gmp' => '0.0' ),
		array( 'date' => '2026-10-26', 'gmp' => '₹0' ),
		array( 'date' => '2026-10-27', 'gmp' => 15 ),
	)
);
$hist = ipob_gmp_history( 'core4-engineers' );
check( 'gmp history filters out 0 quotes', count( $hist ) === 1 );
check( 'gmp history keeps positive quote', isset( $hist[0]['gmp'] ) && 15 == $hist[0]['gmp'] );

// ---- 3.10: N26 Open IPOs dangling comma rewrite ----
$raw_intro = 'Live tracker for <strong>Currently Open Indian IPOs</strong> (October 2026), confirmed issues <strong>opening next</strong>, and the <strong>upcoming IPO pipeline for October — December 2026</strong> across NSE and BSE (Mainboard &amp; SME). Automatically updated as bidding windows open and close.';
$cleaned_intro = ipob_editor_intro( $raw_intro );
check( 'open ipos dangling comma sentence rewritten', false === strpos( $cleaned_intro, 'confirmed issues <strong>opening next</strong>,' ) );
check( 'open ipos clean intro contains main sentence', false !== strpos( $cleaned_intro, 'Live tracker for <strong>Currently Open Indian IPOs</strong> across NSE and BSE' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo $r['fail'] ? 'FAILURES: ' . $r['fail'] . ' / ' . ($r['pass'] + $r['fail']) . "\n" : 'ALL TESTS PASSED (' . $r['pass'] . " assertions)\n";
exit( $r['fail'] ? 1 : 0 );
