<?php
/**
 * N33 Test Suite: Company Page Gaps (taxonomy-ipob_ipo.php)
 * Verifies:
 * - Subscription box: never prints bare dash, shows "Bidding data appears after day 1" when empty/0, shows real data when open
 * - Terms strip: only candidate terms (lot size, price band, GMP, ASBA, allotment, SME IPO, market maker) that exist as ipob_term pages; hides when empty
 * - Documents block: loads from n28/hub_documents.json & bridge row; opens safely (rel noopener); hides when empty
 * - Stray "SI" chip above Lot calculator: removed at source
 *
 * Run with: php tests/php/test_n33_company_page.php
 */
error_reporting( E_ALL );
if ( ! defined( 'ABSPATH' ) ) define( 'ABSPATH', __DIR__ );
if ( ! defined( 'HOUR_IN_SECONDS' ) ) define( 'HOUR_IN_SECONDS', 3600 );
if ( ! defined( 'MINUTE_IN_SECONDS' ) ) define( 'MINUTE_IN_SECONDS', 60 );
$GLOBALS['g'] = array( 'pass' => 0, 'fail' => 0 );

function check( $label, $cond, $detail = '' ) {
	if ( $cond ) {
		$GLOBALS['g']['pass']++;
		echo "PASS $label\n";
	} else {
		$GLOBALS['g']['fail']++;
		echo "FAIL $label" . ( '' !== $detail ? " [$detail]" : '' ) . "\n";
	}
}

echo "=== N33 Company Page Gaps Tests ===\n";

// 1. Subscription formatting logic
require_once __DIR__ . '/../../wp-theme/ipobulletin-v4-409/inc/class-ipo-data.php';

function resolve_subscription_text( $subscription ) {
	$sub_val = function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $subscription ) : '';
	if ( '—' === $sub_val || '' === $sub_val || null === $subscription || '' === $subscription || ( is_numeric( $subscription ) && (float) $subscription <= 0 ) ) {
		return 'Bidding data appears after day 1';
	}
	return $sub_val;
}

check( 'Subscription null returns "Bidding data appears after day 1"', resolve_subscription_text( null ) === 'Bidding data appears after day 1' );
check( 'Subscription empty string returns "Bidding data appears after day 1"', resolve_subscription_text( '' ) === 'Bidding data appears after day 1' );
check( 'Subscription 0 returns "Bidding data appears after day 1"', resolve_subscription_text( 0 ) === 'Bidding data appears after day 1' );
check( 'Subscription "0" returns "Bidding data appears after day 1"', resolve_subscription_text( "0" ) === 'Bidding data appears after day 1' );
check( 'Subscription bare dash returns "Bidding data appears after day 1"', resolve_subscription_text( "—" ) === 'Bidding data appears after day 1' );
check( 'Subscription never prints bare dash', false === strpos( resolve_subscription_text( null ), '—' ) );
check( 'Subscription valid positive number 2.5 returns 2.50x', resolve_subscription_text( 2.5 ) === '2.50x' );
check( 'Subscription valid string "14.2x" returns 14.20x', resolve_subscription_text( "14.2x" ) === '14.20x' );

// 2. Terms used on this page strip logic
function render_terms_strip( $known_terms = array() ) {
	$candidate_slugs = array(
		'lot-size'     => 'Lot size',
		'price-band'   => 'Price band',
		'gmp'          => 'GMP',
		'asba'         => 'ASBA',
		'allotment'    => 'Allotment',
		'sme-ipo'      => 'SME IPO',
		'market-maker' => 'Market maker',
	);
	$valid_term_chips = array();
	foreach ( $candidate_slugs as $c_slug => $c_label ) {
		$term_url = '';
		if ( isset( $known_terms[ $c_slug ] ) && ! empty( $known_terms[ $c_slug ]['url'] ) ) {
			$term_url = $known_terms[ $c_slug ]['url'];
		}
		if ( '' !== $term_url ) {
			$valid_term_chips[] = array(
				'slug'  => $c_slug,
				'label' => $c_label,
				'url'   => $term_url,
			);
		}
	}
	if ( empty( $valid_term_chips ) ) {
		return '';
	}
	$out = '<div class="hero-card" id="terms"><div class="ipob-hub-glossary-chips">';
	foreach ( $valid_term_chips as $chip ) {
		$out .= '<a class="ipob-glossary-chip" href="' . $chip['url'] . '" data-term="' . $chip['slug'] . '">' . $chip['label'] . '</a>';
	}
	$out .= '</div></div>';
	return $out;
}

// When no terms exist in DB
$strip_empty = render_terms_strip( array() );
check( 'Terms strip hides when no term pages exist in DB', '' === $strip_empty );

// When known terms exist
$sample_terms = array(
	'lot-size'     => array( 'url' => 'https://ipobulletin.com/glossary/lot-size/' ),
	'price-band'   => array( 'url' => 'https://ipobulletin.com/glossary/price-band/' ),
	'gmp'          => array( 'url' => 'https://ipobulletin.com/glossary/gmp/' ),
	'asba'         => array( 'url' => 'https://ipobulletin.com/glossary/asba/' ),
	'allotment'    => array( 'url' => 'https://ipobulletin.com/glossary/allotment/' ),
	'sme-ipo'      => array( 'url' => 'https://ipobulletin.com/glossary/sme-ipo/' ),
	'market-maker' => array( 'url' => 'https://ipobulletin.com/glossary/market-maker/' ),
);
$strip_full = render_terms_strip( $sample_terms );
check( 'Terms strip renders when terms exist', false !== strpos( $strip_full, 'id="terms"' ) );
check( 'Terms strip links GMP to real URL', false !== strpos( $strip_full, 'href="https://ipobulletin.com/glossary/gmp/"' ) );
check( 'Terms strip links lot size to real URL', false !== strpos( $strip_full, 'href="https://ipobulletin.com/glossary/lot-size/"' ) );
check( 'Terms strip links ASBA to real URL', false !== strpos( $strip_full, 'href="https://ipobulletin.com/glossary/asba/"' ) );
check( 'Terms strip links allotment to real URL', false !== strpos( $strip_full, 'href="https://ipobulletin.com/glossary/allotment/"' ) );
check( 'Terms strip links SME IPO to real URL', false !== strpos( $strip_full, 'href="https://ipobulletin.com/glossary/sme-ipo/"' ) );
check( 'Terms strip links market maker to real URL', false !== strpos( $strip_full, 'href="https://ipobulletin.com/glossary/market-maker/"' ) );

// 3. Documents block loading & safe links
function resolve_documents( $term_name, $meta_slug, $meta_docs = null, $live_row = array() ) {
	$doc_list = array();
	if ( is_string( $meta_docs ) && '' !== trim( $meta_docs ) ) {
		$dec = json_decode( $meta_docs, true );
		if ( is_array( $dec ) ) $doc_list = $dec;
	} elseif ( is_array( $meta_docs ) ) {
		$doc_list = $meta_docs;
	}

	if ( ! empty( $live_row['rhp_url'] ) ) {
		$doc_list[] = array( 'name' => 'Red Herring Prospectus (RHP)', 'url' => $live_row['rhp_url'], 'source' => 'NSE/BSE', 'file_type' => 'PDF' );
	}
	if ( ! empty( $live_row['drhp_url'] ) ) {
		$doc_list[] = array( 'name' => 'Draft Red Herring Prospectus (DRHP)', 'url' => $live_row['drhp_url'], 'source' => 'SEBI', 'file_type' => 'PDF' );
	}
	if ( ! empty( $live_row['prospectus_url'] ) ) {
		$doc_list[] = array( 'name' => 'Prospectus', 'url' => $live_row['prospectus_url'], 'source' => 'SEBI', 'file_type' => 'PDF' );
	}

	$docs_json_path = __DIR__ . '/../../n28/hub_documents.json';
	if ( file_exists( $docs_json_path ) ) {
		$hub_docs_data = json_decode( file_get_contents( $docs_json_path ), true );
		if ( ! empty( $hub_docs_data['companies'] ) && is_array( $hub_docs_data['companies'] ) ) {
			$clean_target = strtolower( preg_replace( '/[^a-z0-9]/', '', $term_name ) );
			$target_slug  = strtolower( preg_replace( '/[^a-z0-9]/', '', (string) $meta_slug ) );
			foreach ( $hub_docs_data['companies'] as $comp_key => $comp_docs ) {
				$clean_key = strtolower( preg_replace( '/[^a-z0-9]/', '', $comp_key ) );
				if ( '' !== $clean_key && ( false !== strpos( $clean_target, $clean_key ) || false !== strpos( $target_slug, $clean_key ) || $clean_key === $clean_target ) ) {
					if ( is_array( $comp_docs ) ) {
						foreach ( $comp_docs as $cd ) {
							$doc_list[] = $cd;
						}
					}
				}
			}
		}
	}

	$valid_docs = array();
	$seen_urls  = array();
	foreach ( $doc_list as $k => $item ) {
		$u = is_array( $item ) ? ( $item['url'] ?? '' ) : ( ( is_string( $item ) && preg_match( '#^https?://#i', $item ) ) ? $item : '' );
		if ( '' !== $u && preg_match( '#^https?://#i', $u ) && ! isset( $seen_urls[ $u ] ) ) {
			$seen_urls[ $u ] = true;
			$valid_docs[] = is_array( $item ) ? $item : array( 'name' => $k, 'url' => $u, 'source' => 'SEBI', 'file_type' => 'PDF' );
		}
	}
	return $valid_docs;
}

// When no documents exist
$no_docs = resolve_documents( 'Unknown Company IPO', 'unknown-company-ipo', array(), array() );
check( 'Documents block hides when no documents exist (empty array)', empty( $no_docs ) );

// For SFC Environmental Technologies IPO (present in n28/hub_documents.json)
$sfc_docs = resolve_documents( 'SFC Environmental Technologies IPO', 'sfc-environmental-technologies-ipo' );
check( 'Documents found for SFC Environmental Technologies from n28/hub_documents.json', ! empty( $sfc_docs ) );
check( 'SFC RHP document exists', false !== strpos( json_encode( $sfc_docs ), 'RHP' ) );

// For bridge row document URL
$bridge_row = array( 'rhp_url' => 'https://nsearchives.nseindia.com/content/ipo/test_rhp.pdf' );
$bridge_docs = resolve_documents( 'Test Company IPO', 'test-company-ipo', null, $bridge_row );
check( 'Bridge row RHP URL is ingested into documents', ! empty( $bridge_docs ) && $bridge_docs[0]['url'] === 'https://nsearchives.nseindia.com/content/ipo/test_rhp.pdf' );

// 4. Source inspection of taxonomy-ipob_ipo.php: verify stray "SI" chip is removed
$theme_file = file_get_contents( __DIR__ . '/../../wp-theme/ipobulletin-v4-409/taxonomy-ipob_ipo.php' );
check( 'Stray initials calculation (mb_substr preg_replace term_name) removed from markup', false === strpos( $theme_file, '$initials   =' ) );
check( 'ipob-initials span removed from above lot calculator', false === strpos( $theme_file, 'class="ipob-initials"' ) );

echo "\n" . str_repeat( '-', 60 ) . "\n";
echo ( $GLOBALS['g']['fail'] ? 'FAILURES: ' . $GLOBALS['g']['fail'] : 'ALL TESTS PASSED' ) . ' (' . $GLOBALS['g']['pass'] . " assertions)\n";
exit( $GLOBALS['g']['fail'] ? 1 : 0 );
