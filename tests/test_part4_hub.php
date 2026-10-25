<?php
/**
 * N22 Part 4 (§4.x): Hub page quality tests.
 * Extracts Part 4 functions from functions.php via string search and tests them.
 *
 *     php tests/test_part4_hub.php
 */
error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'WEEK_IN_SECONDS', 604800 );
define( 'DAY_IN_SECONDS', 86400 );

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
function get_option( $k, $d = false ) { return $d; }
function update_option() { return true; }
function _x() {} function __() {} function _e() {} function _n() {}
function is_wp_error() { return false; }
function wp_kses_post( $s ) { return $s; }
function wpautop( $s ) { return $s; }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function wp_strip_all_tags( $s ) { return strip_tags((string)$s); }
function wp_json_encode( $v ) { return json_encode( $v ); }
function get_template_directory() { return dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4'; }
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
	if ( '' === $key ) { return $all; }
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
function is_main_query() { return true; }
function wp_date( $f, $ts = null, $tz = null ) {
	if ( null === $ts ) { $ts = time(); }
	$dt = new DateTime( '@' . $ts );
	$dt->setTimezone( $tz ?: new DateTimeZone( date_default_timezone_get() ) );
	return $dt->format( $f );
}
function wp_timezone() { return null; }
function number_format_i18n( $n, $d = 0 ) { return number_format( $n, $d ); }
function human_time_diff( $a, $b ) { return '2 days'; }
function comment_ID() {}
function comment_class() {}
function comment_text() {}
function comment_reply_link() {}
function get_comment_author( $c ) { return ''; }
function get_comment_time( $f ) { return 0; }
function wp_parse_url( $url, $comp = false ) { return parse_url( $url, $comp ); }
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
function wp_remote_get() { return new class { public function get_body() { return '[]'; } }; }
function wp_remote_retrieve_body( $r ) { return '[]'; }
function wp_remote_retrieve_response_code( $r ) { return 404; }
function get_site_transient() { return false; }
function set_site_transient() { return true; }
function delete_site_transient() {}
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
function in_the_loop() { return false; }
function comments_template() {}
function paginate_links() { return ''; }

// ---- extract one function definition from a source file via string search ----
function extract_fn_v2( $filename, $funcname ) {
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

// ---- Part 4 functions to extract ----
$extracted = 0;
$target_fns = array(
	'ipob_match_key',
	'ipob_gmp_hub_text',
	'ipob_estimate_dates',
	'ipob_dates_valid',
	'ipob_hub_faq_json_ld',
	'ipob_hub_glossary_chips',
	'ipob_milestone_timeline',
	'ipob_short_date',
	'ipob_status_label',
	'ipob_issue_status',
	'ipob_format_issue_size',
);
foreach ( $target_fns as $fn ) {
	$code = extract_fn_v2( $src, $fn );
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

check( 'extracted all 11 Part 4 target functions', $extracted === 11, "got $extracted" );

// ---- 4.5: GMP hub text — null → "Not available", value → "₹{val}" ----
check( 'gmp_hub_text null → Not available', 'Not available' === ipob_gmp_hub_text( null ) );
check( 'gmp_hub_text empty string → Not available', 'Not available' === ipob_gmp_hub_text( '' ) );
check( 'gmp_hub_text "n/a" → Not available', 'Not available' === ipob_gmp_hub_text( 'n/a' ) );
check( 'gmp_hub_text "250" → ₹250', '₹250' === ipob_gmp_hub_text( '250' ) );
check( 'gmp_hub_text "GMP n/a" → Not available', 'Not available' === ipob_gmp_hub_text( 'GMP n/a' ) );

// ---- 4.3: T+1/T+2/T+3 date estimation ----
// Close on 22 Oct 2026 (Thu). T+1 allotment (23 Oct), T+2 refund/credit (26 Oct), T+3 listing (27 Oct).
$est = ipob_estimate_dates( array(
	'close_date' => '2026-10-22',
	// allotment_date, refund_date, credit_date, listing_date all missing
) );
check( 'T+1: allotment estimated', isset( $est['allotment_date'] ) && '' !== $est['allotment_date'] );
check( 'T+2: refund estimated', isset( $est['refund_date'] ) && '' !== $est['refund_date'] );
check( 'T+2: credit estimated', isset( $est['credit_date'] ) && '' !== $est['credit_date'] );
check( 'T+3: listing estimated', isset( $est['listing_date'] ) && '' !== $est['listing_date'] );
// Close 22 Oct (Thu) → T+1 allotment = 23 Oct (Fri), T+2 credit = 26 Oct (Mon), T+3 listing = 27 Oct (Tue)
check( 'T+1: allotment is 1 business day after close (2026-10-23)', '2026-10-23' === $est['allotment_date'], "got {$est['allotment_date']}" );
check( 'T+2: credit is 2 business days after close (2026-10-26)', '2026-10-26' === $est['credit_date'], "got {$est['credit_date']}" );
// Existing dates are preserved
$est_preserve = ipob_estimate_dates( array(
	'close_date'     => '2026-10-22',
	'allotment_date' => '2026-10-25',
	'listing_date'   => '2026-10-28',
) );
check( 'T+3: existing allotment_date preserved', '2026-10-25' === $est_preserve['allotment_date'] );
check( 'T+3: existing listing_date preserved', '2026-10-28' === $est_preserve['listing_date'] );
// No close_date → no estimation
$est_none = ipob_estimate_dates( array( 'name' => 'NoDates' ) );
check( 'T+3: no close_date → no estimation', ! isset( $est_none['allotment_date'] ) );

// ---- 4.9: FAQPage JSON-LD ----
$faqs = array(
	array( 'q' => 'Q1', 'a' => 'A1' ),
	array( 'q' => 'Q2', 'a' => 'A2' ),
	array( 'q' => '',  'a' => 'A3' ), // should be filtered out
);
$ld = ipob_hub_faq_json_ld( $faqs );
check( 'faq_json_ld is non-empty for valid FAQs', '' !== $ld );
check( 'faq_json_ld contains FAQPage type', false !== strpos( $ld, '"@type":"FAQPage"' ) );
check( 'faq_json_ld contains Question type', false !== strpos( $ld, '"@type":"Question"' ) );
check( 'faq_json_ld contains Answer type', false !== strpos( $ld, '"acceptedAnswer"' ) );
$decoded = json_decode( trim( str_replace( array( '<script type="application/ld+json">', '</script>' ), '', $ld ) ), true );
check( 'faq_json_ld decodes to valid JSON', is_array( $decoded ) );
check( 'faq_json_ld has 2 mainEntity items (filtered)', isset( $decoded['mainEntity'] ) && count( $decoded['mainEntity'] ) === 2 );
check( 'faq_json_ld empty for no valid FAQs', '' === ipob_hub_faq_json_ld( array() ) );
check( 'faq_json_ld empty for all-empty FAQs', '' === ipob_hub_faq_json_ld( array( array( 'q' => '', 'a' => '' ) ) ) );

// ---- 4.10: Glossary chips ----
$terms = array(
	'GMP'   => 'Grey Market Premium',
	'ASBA'  => 'Application Supported by Blocked Amount',
	'RHP'   => 'Red Herring Prospectus',
	'CE'    => 'Corporate Entity',
);
$text_with_gmp = 'This IPO has a GMP of ₹250 and lists on NSE.';
$chips = ipob_hub_glossary_chips( $text_with_gmp, $terms );
check( 'glossary_chips finds GMP in text', false !== strpos( $chips, '>GMP<' ) );
check( 'glossary_chips links to /glossary/gmp/', false !== strpos( $chips, '/glossary/gmp/' ) );
check( 'glossary_chips empty when no term found', '' === ipob_hub_glossary_chips( 'Nothing here', $terms ) );
check( 'glossary_chips empty for empty text', '' === ipob_hub_glossary_chips( '', $terms ) );

// ---- 4.3: Milestone timeline ----
$row = ipob_estimate_dates( array(
	'open_date'   => '2026-10-20',
	'close_date'  => '2026-10-22',
) );
$tl = ipob_milestone_timeline( $row );
check( 'milestone_timeline renders HTML', false !== strpos( $tl, 'ipob-milestone-timeline' ) );
check( 'milestone_timeline has Bidding opens step', false !== strpos( $tl, 'Bidding opens' ) );
check( 'milestone_timeline has Bidding closes step', false !== strpos( $tl, 'Bidding closes' ) );
check( 'milestone_timeline has Allotment step', false !== strpos( $tl, 'Allotment' ) );
check( 'milestone_timeline has Refund step', false !== strpos( $tl, 'Refund' ) );
check( 'milestone_timeline has Credit step', false !== strpos( $tl, 'Credit to demat' ) );
check( 'milestone_timeline has Listing step', false !== strpos( $tl, 'Listing' ) );
check( 'milestone_timeline has estimated allotment date', false !== strpos( $tl, '2026-10-23' ) || false !== strpos( $tl, '23 Oct 2026' ) );
check( 'milestone_timeline empty row shows placeholder', false !== strpos( ipob_milestone_timeline( array() ), 'Dates will appear' ) );

// ---- 4.5: GMP null never shows "To be announced" on hub ----
$hub_gmp = ipob_gmp_hub_text( null );
check( 'hub GMP does not say "To be announced"', 'To be announced' !== $hub_gmp );
check( 'hub GMP says "Not available"', 'Not available' === $hub_gmp );

// ---- 4.10: No stray "CE" badge in glossary chips output ----
$ce_text = 'Company with CE and GMP';
$ce_chips = ipob_hub_glossary_chips( $ce_text, $terms );
check( 'no CE badge term in chips output (CE is not a glossary term)', false === strpos( $ce_chips, '>CE<' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo $r['fail'] ? 'FAILURES: ' . $r['fail'] . ' / ' . ($r['pass'] + $r['fail']) . "\n" : 'ALL TESTS PASSED (' . $r['pass'] . " assertions)\n";
exit( $r['fail'] ? 1 : 0 );
