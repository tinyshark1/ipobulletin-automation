<?php
/**
 * IPO hub (4.1.0 Core4 redesign): one living page per issue.
 *
 * Layout:
 *   1. Header: SME/Mainboard badge, status badge, H1, one-line summary
 *   2. Dates strip: horizontal stepper (Open, Close, Allotment, Refund, Credit, Listing)
 *   3. Key-facts boxes (2-col desktop, 1-col mobile <700px)
 *   4. Subscribe-to-updates (after dates strip + key facts)
 *   5. Reservation/quota table (if exists)
 *   6. GMP box + Subscription box
 *   7. Allotment box
 *   8. About + Financials
 *   9. Documents
 *  10. FAQ + "Terms used on this page" strip
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$term        = get_queried_object();
$hub_type    = 'term';
$hub_id      = ( $term && isset( $term->term_id ) ) ? (int) $term->term_id : 0;
$term_name   = $term ? $term->name : 'Company IPO Hub';
$term_slug   = ( $term && isset( $term->slug ) ) ? $term->slug : '';
$term_desc   = $term ? $term->description : '';
$is_hub_post = is_singular( 'ipob_hub' );
if ( $is_hub_post ) {
	$hub_type  = 'post';
	$hub_id    = (int) get_the_ID();
	$term_name = get_the_title( $hub_id );
	$term_slug = get_post_field( 'post_name', $hub_id );
	$term_desc = '';
}

$meta = function ( $key, $default = '' ) use ( $hub_type, $hub_id ) {
	if ( function_exists( 'ipob_data_hub_meta' ) && $hub_id ) {
		return ipob_data_hub_meta( $hub_type, $hub_id, $key, $default );
	}
	return $default;
};

// N36-1: Resolve live API row using 4-step general resolver and cache
$live = function_exists( 'ipob_resolve_company_api_row' )
	? ipob_resolve_company_api_row( $term_name, $term_slug, $hub_id, $hub_type )
	: array();

if ( function_exists( 'ipob_estimate_dates' ) && is_array( $live ) && ! empty( $live ) ) {
	$live = ipob_estimate_dates( $live );
}

// Source of truth order: API first; post/term meta only if API row is missing or empty.
$f = function ( $name, $default = '' ) use ( $live, $meta ) {
	if ( isset( $live[ $name ] ) && '' !== $live[ $name ] && null !== $live[ $name ] ) {
		return $live[ $name ];
	}
	return $meta( $name, $default );
};

$status_raw   = strtolower( (string) $f( 'status' ) );
$hub_board    = (string) $f( 'board' );
$open_date               = (string) $f( 'open_date' );
$close_date              = (string) $f( 'close_date' );
$allotment_date          = (string) $f( 'allotment_date' );
$allotment_date_expected = (string) $f( 'allotment_date_expected' );
$listing_date            = (string) $f( 'listing_date' );
$listing_date_expected   = (string) $f( 'listing_date_expected' );
$price_band   = (string) $f( 'price_band' );
$issue_price  = (string) $f( 'issue_price' );
$listing_price= (string) $f( 'listing_price' );
$listing_close= $f( 'listing_close' );
$listing_gain_pct = $f( 'listing_gain_pct' );
$subscription = $f( 'subscription' );
$gmp          = $f( 'gmp' );
$gmp_updated  = (string) $f( 'gmp_updated' );
$sources_n    = (int) $f( 'sources_n' );
$lot_size     = (int) $f( 'lot_size' );
$issue_size   = (string) $f( 'issue_size' );

$is_listed   = 'listed' === $status_raw;
$is_open     = in_array( $status_raw, array( 'open', 'bidding', 'live' ), true )
	|| ( '' !== $close_date && $close_date >= gmdate( 'Y-m-d' ) && '' !== $open_date && $open_date <= gmdate( 'Y-m-d' ) );
$is_closed   = 'closed' === $status_raw || $is_listed || ( '' !== $close_date && $close_date < gmdate( 'Y-m-d' ) );

// Single formatted issue size. For closed IPOs without announced size, suppress placeholder.
$issue_size_formatted = '';
if ( '' !== $issue_size && null !== $issue_size ) {
	$issue_size_formatted = function_exists( 'ipob_format_issue_size' ) ? ipob_format_issue_size( $issue_size ) : $issue_size;
} elseif ( ! $is_closed ) {
	$issue_size_formatted = 'To be announced';
}

$pill        = function_exists( 'ipob_status_label' )
	? ipob_status_label( array_merge( array( 'status' => $status_raw ), $live ) )
	: ( $is_listed ? 'Listed' : ( $is_open ? 'Open' : 'Upcoming' ) );
$fmt         = function ( $iso, $fallback = '' ) use ( $is_closed ) {
	if ( '' === trim( (string) $iso ) ) return $is_closed ? '' : ( '' !== $fallback ? $fallback : 'To be announced' );
	return function_exists( 'ipob_short_date' ) ? ipob_short_date( $iso ) : (string) $iso;
};

// GMP: never "0"; shows "No quote yet" when null/empty/zero, "₹X" when positive (Part 9).
$gmp_text          = function_exists( 'ipob_gmp_hub_text' )
	? ipob_gmp_hub_text( $gmp )
	: ( ( null !== $gmp && '' !== $gmp && '0' !== (string) $gmp ) ? '₹' . $gmp : 'No quote yet' );
$sub_val = function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $subscription ) : '';
if ( '—' === $sub_val || '' === $sub_val || null === $subscription || '' === $subscription || ( is_numeric( $subscription ) && (float) $subscription <= 0 ) ) {
	$subscription_text = 'Bidding data appears after day 1';
} else {
	$subscription_text = $sub_val;
}

// N27 §3: Hub is indexable when it has a name, status from dates, price band or dates, or About block.
// noindex ONLY for hubs with no dates and no price band.
$has_dates = ( ! empty( $open_date ) || ! empty( $close_date ) || ! empty( $listing_date ) );
$has_price = ( ! empty( $price_band ) );
$has_about = ( ! empty( $meta( 'company_profile', '' ) ) || ! empty( $meta( 'about', '' ) ) );

if ( ! $has_dates && ! $has_price && ! $has_about ) {
	add_action( 'wp_head', function () { echo '<meta name="robots" content="noindex,follow">' . "\n"; } );
}

// Min investment: one retail lot at the upper price band.
$upper = 0;
if ( preg_match( '/(\d+(?:\.\d+)?)\s*$/', str_replace( ',', '', $price_band ), $m ) ) {
	$upper = (float) $m[1];
}
$min_investment = $lot_size > 0 && $upper > 0
	? '₹' . number_format_i18n( $lot_size * $upper )
	: 'To be announced';

// Key-meta fields from term meta.
$fresh_ofs     = (string) $meta( 'fresh_vs_ofs', (string) $meta( 'fresh_ofs', '' ) );
$face_value    = (string) $meta( 'face_value', '' );
$registrar     = (string) $f( 'registrar', (string) $meta( 'registrar', '' ) );
$lead_manager  = (string) $meta( 'lead_manager', '' );
$market_maker  = (string) $meta( 'market_maker', '' );

// JSON decode helper for meta fields
$get = function ( $key ) use ( $meta ) {
	$v = $meta( $key, '' );
	if ( '' === $v ) return null;
	$decoded = json_decode( (string) $v, true );
	return ( JSON_ERROR_NONE === json_last_error() ) ? $decoded : $v;
};

// A5: Preserve all-caps acronyms (e.g. Eaaa -> EAAA, Smc -> SMC, Nse -> NSE, Bse -> BSE, Sebi -> SEBI)
$raw_name     = ! empty( $term_name ) ? $term_name : ( ! empty( $live['name'] ) ? $live['name'] : 'Company' );
$company_name = trim( preg_replace( '/\s+IPO$/i', '', $raw_name ) );
$acronym_fixes = array(
	'/\bEaaa\b/i' => 'EAAA',
	'/\bSmc\b/i'  => 'SMC',
	'/\bNse\b/i'  => 'NSE',
	'/\bBse\b/i'  => 'BSE',
	'/\bSebi\b/i' => 'SEBI',
);
foreach ( $acronym_fixes as $pattern => $replacement ) {
	$company_name = preg_replace( $pattern, $replacement, $company_name );
}
$h1 = $company_name . ' IPO: Dates, Price Band, GMP, Subscription and Listing';
?>
<main class="container" style="padding-top:24px; padding-bottom:24px;">

	<!-- 1. HEADER -->
	<div style="padding-bottom:16px;">
		<div class="hero-pill-row">
			<span class="badge-teal"><?php echo ( 'sme' === strtolower( $hub_board ) ) ? 'SME' : 'Mainboard'; ?></span>
			<span class="badge-teal ipob-status-pill"><?php echo esc_html( $pill ); ?></span>
		</div>
		<h1 class="hero-title" style="margin:10px 0 8px;"><?php echo esc_html( $h1 ); ?></h1>
		<?php if ( $term_desc ) : ?>
			<p class="hero-sub"><?php echo esc_html( wp_strip_all_tags( $term_desc ) ); ?></p>
		<?php else :
			$summary = '';
			if ( '' !== $close_date && '' !== $open_date ) {
				$summary = 'Bidding ' . $fmt( $open_date ) . '–' . $fmt( $close_date ) . '. ';
			}
			if ( '' !== $price_band ) {
				$summary .= 'Price band ' . esc_html( $price_band ) . ' per share. ';
			}
			if ( $lot_size > 0 ) {
				$summary .= 'Lot size ' . number_format_i18n( $lot_size ) . ' shares. ';
			}
			if ( '' !== $min_investment && 'To be announced' !== $min_investment ) {
				$summary .= 'Minimum investment ' . $min_investment . '. ';
			}
			if ( ! $is_listed && $gmp_text !== 'No quote yet' ) {
				$summary .= 'GMP ' . esc_html( $gmp_text ) . '. ';
			} elseif ( $is_listed && '' !== (string) $listing_close && null !== $listing_close ) {
				$gain_str = '';
				if ( null !== $listing_gain_pct && '' !== (string) $listing_gain_pct ) {
					$f_gain = (float) $listing_gain_pct;
					$gain_str = ' (' . ( $f_gain >= 0 ? '+' : '' ) . number_format( $f_gain, 2 ) . '%)';
				}
				$summary .= 'Listing close ₹' . esc_html( $listing_close . $gain_str ) . '. ';
			}
			$summary = rtrim( $summary );
			if ( '' !== $summary ) : ?>
				<p class="hero-sub"><?php echo esc_html( $summary ); ?></p>
			<?php endif;
		endif; ?>
	</div>

<?php
	$documents = isset( $documents ) ? $documents : ( isset( $get ) ? $get( 'documents' ) : null );
	$doc_list  = array();
	if ( is_string( $documents ) && '' !== trim( $documents ) ) {
		$dec = json_decode( $documents, true );
		if ( is_array( $dec ) ) {
			$doc_list = $dec;
		}
	} elseif ( is_array( $documents ) ) {
		$doc_list = $documents;
	}

	// Add bridge row document URLs
	if ( ! empty( $live['rhp_url'] ) ) {
		$doc_list[] = array( 'name' => 'Red Herring Prospectus (RHP)', 'url' => $live['rhp_url'], 'source' => 'NSE/BSE', 'file_type' => 'PDF' );
	}
	if ( ! empty( $live['drhp_url'] ) ) {
		$doc_list[] = array( 'name' => 'Draft Red Herring Prospectus (DRHP)', 'url' => $live['drhp_url'], 'source' => 'SEBI', 'file_type' => 'PDF' );
	}
	if ( ! empty( $live['prospectus_url'] ) ) {
		$doc_list[] = array( 'name' => 'Prospectus', 'url' => $live['prospectus_url'], 'source' => 'SEBI', 'file_type' => 'PDF' );
	}

	// Add from n28/hub_documents.json
	$docs_json_path = dirname( dirname( __DIR__ ) ) . '/n28/hub_documents.json';
	if ( file_exists( $docs_json_path ) ) {
		$hub_docs_data = json_decode( file_get_contents( $docs_json_path ), true );
		if ( ! empty( $hub_docs_data['companies'] ) && is_array( $hub_docs_data['companies'] ) ) {
			$clean_target = strtolower( preg_replace( '/[^a-z0-9]/', '', $term_name ) );
			$target_slug  = strtolower( preg_replace( '/[^a-z0-9]/', '', (string) $meta( 'slug', '' ) ) );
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
			if ( is_array( $item ) ) {
				$valid_docs[] = $item;
			} else {
				$valid_docs[] = array(
					'name'      => is_string( $k ) ? $k : 'Official Document',
					'url'       => $u,
					'source'    => 'SEBI',
					'file_type' => 'PDF',
				);
			}
		}
	}
	?>

	<!-- Section nav: plain anchors, works with JS off (Documents tab hidden if empty, A5) -->
	<nav class="ipob-hub-tabs" aria-label="Sections of this IPO page">
		<a href="#dates">Dates</a>
		<a href="#facts">Details</a>
		<?php if ( $is_listed ) : ?><a href="#gmp">Listing</a><?php else : ?><a href="#gmp">GMP</a><?php endif; ?>
		<a href="#subscription">Subscription</a>
		<a href="#allotment">Allotment</a>
		<a href="#about">About</a>
		<?php if ( ! empty( $valid_docs ) ) : ?>
			<a href="#documents">Documents</a>
		<?php endif; ?>
		<a href="#faq">FAQ</a>
		<a href="#news">Updates</a>
		<a href="#calculator">Calculator</a>
	</nav>

	<!-- 2. DATES STRIP (horizontal stepper) -->
	<div id="dates">
	<?php if ( function_exists( 'ipob_milestone_timeline' ) && ! empty( $open_date ) ) : ?>
		<?php echo ipob_milestone_timeline( $live ); ?>
	<?php else : ?>
		<p class="post-meta-date">Dates will appear here once the company announces them.</p>
	<?php endif; ?>
	</div>

	<!-- 3. KEY FACTS BOXES (2-col desktop, 1-col mobile <700px) -->
	<?php
	$hub_facts_empty = empty( $hub_board ) && empty( $price_band ) && empty( $lot_size ) && empty( $issue_size ) && empty( $fresh_ofs ) && empty( $face_value ) && empty( $registrar ) && empty( $lead_manager ) && empty( $market_maker );
	if ( ! $hub_facts_empty ) : ?>
	<style>
	@media (max-width: 699px) { .ipob-keyfacts-grid { grid-template-columns: 1fr !important; } }
	details.ipob-keyfacts-box summary { cursor: pointer; list-style: none; }
	details.ipob-keyfacts-box[open] summary .ipob-chevron { transform: rotate(180deg); }
	.ipob-chevron { display: inline-block; margin-left: auto; transition: transform .2s; }
	</style>
	<div class="ipob-keyfacts-grid" id="facts" style="display:grid; grid-template-columns:repeat(2, 1fr); gap:16px; margin-bottom:16px;">

		<?php
		// Box 1: Board & pricing
		$box1 = array();
		if ( '' !== $hub_board ) $box1[] = array( 'Board', ( 'sme' === strtolower( $hub_board ) ) ? 'NSE Emerge / BSE SME' : 'NSE / BSE Mainboard' );
		if ( '' !== $price_band ) $box1[] = array( 'Price band', function_exists( 'ipob_format_price_band_display' ) ? ipob_format_price_band_display( $price_band ) : esc_html( $price_band ) );
		if ( '' !== $issue_price && (float) $issue_price > 0 ) {
			$issue_price_label = ( $is_closed && ( $is_listed || ( $live && ! empty( $live['final_issue_price'] ) ) ) ) ? 'Issue price' : 'Price band top';
			$box1[] = array( $issue_price_label, '₹' . number_format_i18n( (float) $issue_price ) );
		}
		if ( $lot_size > 0 ) $box1[] = array( 'Lot size', number_format_i18n( $lot_size ) . ' shares' );
		if ( '' !== $min_investment && 'To be announced' !== $min_investment ) $box1[] = array( 'Minimum investment', $min_investment );
		?>
		<?php if ( $box1 ) : ?>
		<details class="ipob-keyfacts-box" open>
			<summary class="hero-card" style="padding:12px 16px; font-weight:700; display:flex; align-items:center; justify-content:space-between; min-height:56px; box-sizing:border-box; cursor:pointer;">
				<span>Board &amp; pricing</span><span class="ipob-chevron">▼</span>
			</summary>
			<ul style="list-style:none; padding:12px 16px; margin:0; font-size:14px; line-height:1.6;">
				<?php foreach ( $box1 as $item ) : ?>
				<li style="border-bottom:1px solid var(--border-light); padding:6px 0;"><strong><?php echo esc_html( $item[0] ); ?>:</strong> <?php echo esc_html( $item[1] ); ?></li>
				<?php endforeach; ?>
			</ul>
		</details>
		<?php endif; ?>

		<?php
		// Box 2: Issue details — omit rows with absent data (A5)
		$box2 = array();
		if ( '' !== $issue_size_formatted && 'To be announced' !== $issue_size_formatted ) {
			$box2[] = array( 'Issue size', $issue_size_formatted );
		} elseif ( ! $is_closed && '' !== $issue_size_formatted ) {
			$box2[] = array( 'Issue size', $issue_size_formatted );
		}
		if ( '' !== $fresh_ofs ) $box2[] = array( 'Structure', esc_html( $fresh_ofs ) );
		if ( '' !== $face_value ) $box2[] = array( 'Face value', esc_html( $face_value ) );
		?>
		<?php if ( $box2 ) : ?>
		<details class="ipob-keyfacts-box" open>
			<summary class="hero-card" style="padding:12px 16px; font-weight:700; display:flex; align-items:center; justify-content:space-between; min-height:56px; box-sizing:border-box; cursor:pointer;">
				<span>Issue details</span><span class="ipob-chevron">▼</span>
			</summary>
			<ul style="list-style:none; padding:12px 16px; margin:0; font-size:14px; line-height:1.6;">
				<?php foreach ( $box2 as $item ) : ?>
				<li style="border-bottom:1px solid var(--border-light); padding:6px 0;"><strong><?php echo esc_html( $item[0] ); ?>:</strong> <?php echo esc_html( $item[1] ); ?></li>
				<?php endforeach; ?>
			</ul>
		</details>
		<?php endif; ?>

		<?php
		// Box 3: Intermediaries
		$box3 = array();
		if ( '' !== $registrar ) $box3[] = array( 'Registrar', esc_html( $registrar ) );
		if ( '' !== $lead_manager ) $box3[] = array( 'Lead manager', esc_html( $lead_manager ) );
		?>
		<?php if ( $box3 ) : ?>
		<details class="ipob-keyfacts-box" open>
			<summary class="hero-card" style="padding:12px 16px; font-weight:700; display:flex; align-items:center; justify-content:space-between; min-height:56px; box-sizing:border-box; cursor:pointer;">
				<span>Intermediaries</span><span class="ipob-chevron">▼</span>
			</summary>
			<ul style="list-style:none; padding:12px 16px; margin:0; font-size:14px; line-height:1.6;">
				<?php foreach ( $box3 as $item ) : ?>
				<li style="border-bottom:1px solid var(--border-light); padding:6px 0;"><strong><?php echo esc_html( $item[0] ); ?>:</strong> <?php echo esc_html( $item[1] ); ?></li>
				<?php endforeach; ?>
			</ul>
		</details>
		<?php endif; ?>

		<?php
		// Box 4: Market maker
		if ( '' !== $market_maker ) : ?>
		<details class="ipob-keyfacts-box" open>
			<summary class="hero-card" style="padding:12px 16px; font-weight:700; display:flex; align-items:center; justify-content:space-between; min-height:56px; box-sizing:border-box; cursor:pointer;">
				<span>Market maker</span><span class="ipob-chevron">▼</span>
			</summary>
			<ul style="list-style:none; padding:12px 16px; margin:0; font-size:14px; line-height:1.6;">
				<li style="border-bottom:1px solid var(--border-light); padding:6px 0;"><?php echo esc_html( $market_maker ); ?></li>
			</ul>
		</details>
		<?php endif; ?>

	</div>
	<?php endif; ?>

	<!-- 3b. COMPANY PROFILE ("ABOUT") BLOCK (N27 §4) -->
	<?php
	$company_profile = $meta( 'company_profile', null );
	if ( is_string( $company_profile ) ) {
		$company_profile = json_decode( $company_profile, true );
	}
	$about_rendered = false;
	$is_verified = function( $section ) {
		return is_array( $section ) && in_array( $section['confidence'] ?? '', array( 'verified', 'document' ), true );
	};
	?>
	<?php if ( is_array( $company_profile ) && ! empty( $company_profile ) ) : ?>
		<?php $about_rendered = true; ?>
		<section class="hero-card" id="about" style="margin-bottom:24px; padding:20px;">
			<h2 style="font-size:18px; font-weight:700; margin:0 0 14px;">About <?php echo esc_html( $company_profile['company_name'] ?? $company_name ); ?></h2>

			<?php
			// 1. What it does
			$wid = $company_profile['what_it_does'] ?? null;
			if ( $is_verified( $wid ) && ! empty( $wid['text'] ) ) : ?>
				<div class="ipob-profile-what" style="margin-bottom:16px;">
					<div class="ipob-profile-text" style="font-size:15px; line-height:1.65; margin:0 0 10px;"><?php echo function_exists( 'ipob_glossary_autolink' ) ? ipob_glossary_autolink( wpautop( esc_html( $wid['text'] ) ) ) : wpautop( esc_html( $wid['text'] ) ); ?></div>
					<?php if ( ! empty( $wid['sector'] ) || ! empty( $wid['industry'] ) ) : ?>
						<p style="font-size:13px; color:var(--text-muted); margin:0 0 8px;">
							<?php if ( ! empty( $wid['sector'] ) ) : ?><strong>Sector:</strong> <?php echo esc_html( $wid['sector'] ); ?><?php endif; ?>
							<?php if ( ! empty( $wid['sector'] ) && ! empty( $wid['industry'] ) ) : ?> &bull; <?php endif; ?>
							<?php if ( ! empty( $wid['industry'] ) ) : ?><strong>Industry:</strong> <?php echo esc_html( $wid['industry'] ); ?><?php endif; ?>
						</p>
					<?php endif; ?>
					<?php if ( ! empty( $wid['products'] ) && is_array( $wid['products'] ) ) : ?>
						<div style="font-size:13px; margin:6px 0 8px;">
							<span style="font-weight:600;">Core products &amp; services:</span>
							<ul style="margin:4px 0 0 20px; padding:0; line-height:1.5;">
								<?php foreach ( $wid['products'] as $p ) : ?>
									<li><?php echo esc_html( $p ); ?></li>
								<?php endforeach; ?>
							</ul>
						</div>
					<?php endif; ?>
					<?php if ( ! empty( $wid['markets_served'] ) ) : ?>
						<p style="font-size:13px; margin:6px 0 0;"><strong style="font-weight:600;">Markets &amp; clients served:</strong> <?php echo esc_html( $wid['markets_served'] ); ?></p>
					<?php endif; ?>
				</div>
			<?php endif; ?>

			<?php
			// 2. Where / Location
			$loc = $company_profile['location'] ?? null;
			if ( $is_verified( $loc ) && ( ! empty( $loc['hq_city'] ) || ! empty( $loc['founded_year'] ) || ! empty( $loc['offices'] ) || ! empty( $loc['promoters'] ) ) ) : ?>
				<div class="ipob-profile-location" style="margin-bottom:16px; padding-top:12px; border-top:1px solid var(--border-light);">
					<h3 style="font-size:15px; font-weight:700; margin:0 0 8px;">Corporate location &amp; leadership</h3>
					<ul style="list-style:none; padding:0; margin:0; font-size:13.5px; line-height:1.6;">
						<?php if ( ! empty( $loc['hq_city'] ) || ! empty( $loc['hq_state'] ) ) : ?>
							<li><strong>Headquarters:</strong> <?php echo esc_html( trim( ( $loc['hq_city'] ?? '' ) . ( ! empty( $loc['hq_state'] ) ? ( ', ' . $loc['hq_state'] ) : '' ), ', ' ) ); ?></li>
						<?php endif; ?>
						<?php if ( ! empty( $loc['founded_year'] ) ) : ?>
							<li><strong>Founded:</strong> <?php echo esc_html( $loc['founded_year'] ); ?></li>
						<?php endif; ?>
						<?php if ( ! empty( $loc['offices'] ) ) : ?>
							<li><strong>Facilities &amp; offices:</strong> <?php echo esc_html( $loc['offices'] ); ?></li>
						<?php endif; ?>
						<?php if ( ! empty( $loc['promoters'] ) && is_array( $loc['promoters'] ) ) : ?>
							<li><strong>Promoters / key leadership:</strong> <?php echo esc_html( implode( ', ', $loc['promoters'] ) ); ?></li>
						<?php endif; ?>
					</ul>
				</div>
			<?php endif; ?>

			<?php
			// 3. Size / Financials
			$fin = $company_profile['financials'] ?? null;
			if ( $is_verified( $fin ) && ( ! empty( $fin['revenue_cr'] ) || ( isset( $fin['pat_cr'] ) && '' !== (string) $fin['pat_cr'] ) || ! empty( $fin['net_worth_cr'] ) || ! empty( $fin['market_cap_cr'] ) ) ) : ?>
				<div class="ipob-profile-financials" style="margin-bottom:16px; padding-top:12px; border-top:1px solid var(--border-light); overflow-x:auto;">
					<h3 style="font-size:15px; font-weight:700; margin:0 0 8px;">Financial scale &amp; valuation</h3>
					<?php if ( ! empty( $fin['period_label'] ) ) : ?>
						<p style="font-size:12px; color:var(--text-muted); margin:0 0 8px;"><?php echo esc_html( $fin['period_label'] ); ?></p>
					<?php endif; ?>
					<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:13.5px; margin-bottom:8px;">
						<thead>
							<tr>
								<?php if ( ! empty( $fin['revenue_cr'] ) ) : ?><th style="text-align:right; padding:6px 8px;">Revenue</th><?php endif; ?>
								<?php if ( isset( $fin['pat_cr'] ) && '' !== (string) $fin['pat_cr'] ) : ?><th style="text-align:right; padding:6px 8px;">PAT (Profit)</th><?php endif; ?>
								<?php if ( ! empty( $fin['net_worth_cr'] ) ) : ?><th style="text-align:right; padding:6px 8px;">Net Worth</th><?php endif; ?>
								<?php if ( isset( $fin['borrowings_cr'] ) && '' !== (string) $fin['borrowings_cr'] ) : ?><th style="text-align:right; padding:6px 8px;">Borrowings</th><?php endif; ?>
								<?php if ( ! empty( $fin['employees'] ) ) : ?><th style="text-align:right; padding:6px 8px;">Employees</th><?php endif; ?>
							</tr>
						</thead>
						<tbody>
							<tr>
								<?php if ( ! empty( $fin['revenue_cr'] ) ) : ?><td style="text-align:right; padding:6px 8px;" class="tnum">₹<?php echo esc_html( number_format_i18n( (float) $fin['revenue_cr'], 2 ) ); ?> Cr</td><?php endif; ?>
								<?php if ( isset( $fin['pat_cr'] ) && '' !== (string) $fin['pat_cr'] ) : ?><td style="text-align:right; padding:6px 8px;" class="tnum">₹<?php echo esc_html( number_format_i18n( (float) $fin['pat_cr'], 2 ) ); ?> Cr</td><?php endif; ?>
								<?php if ( ! empty( $fin['net_worth_cr'] ) ) : ?><td style="text-align:right; padding:6px 8px;" class="tnum">₹<?php echo esc_html( number_format_i18n( (float) $fin['net_worth_cr'], 2 ) ); ?> Cr</td><?php endif; ?>
								<?php if ( isset( $fin['borrowings_cr'] ) && '' !== (string) $fin['borrowings_cr'] ) : ?><td style="text-align:right; padding:6px 8px;" class="tnum">₹<?php echo esc_html( number_format_i18n( (float) $fin['borrowings_cr'], 2 ) ); ?> Cr</td><?php endif; ?>
								<?php if ( ! empty( $fin['employees'] ) ) : ?><td style="text-align:right; padding:6px 8px;" class="tnum"><?php echo esc_html( number_format_i18n( (int) $fin['employees'] ) ); ?></td><?php endif; ?>
							</tr>
						</tbody>
					</table>
					<?php if ( ! empty( $fin['market_cap_cr'] ) && (float) $fin['market_cap_cr'] > 0 ) : ?>
						<p style="font-size:13px; margin:4px 0 0;">
							<strong>Market cap at issue price:</strong> ₹<?php echo esc_html( number_format_i18n( (float) $fin['market_cap_cr'], 2 ) ); ?> Cr
							<span style="font-size:12px; color:var(--text-muted);">(computed: post-issue shares &times; upper band issue price)</span>
						</p>
					<?php endif; ?>
				</div>
			<?php endif; ?>

			<?php
			// 4. Holdings
			$hld = $company_profile['holdings'] ?? null;
			if ( $is_verified( $hld ) && ( ! empty( $hld['promoter_pre_pct'] ) || ! empty( $hld['promoter_post_pct'] ) || ! empty( $hld['lock_in_summary'] ) ) ) : ?>
				<div class="ipob-profile-holdings" style="margin-bottom:16px; padding-top:12px; border-top:1px solid var(--border-light);">
					<h3 style="font-size:15px; font-weight:700; margin:0 0 8px;">Shareholding pattern &amp; lock-in</h3>
					<ul style="list-style:none; padding:0; margin:0; font-size:13.5px; line-height:1.6;">
						<?php if ( ! empty( $hld['promoter_pre_pct'] ) ) : ?>
							<li><strong>Promoter holding pre-issue:</strong> <?php echo esc_html( $hld['promoter_pre_pct'] ); ?>%</li>
						<?php endif; ?>
						<?php if ( ! empty( $hld['promoter_post_pct'] ) ) : ?>
							<li><strong>Promoter holding post-issue:</strong> <?php echo esc_html( $hld['promoter_post_pct'] ); ?>%</li>
						<?php endif; ?>
						<?php if ( ! empty( $hld['public_post_pct'] ) ) : ?>
							<li><strong>Public holding post-issue:</strong> <?php echo esc_html( $hld['public_post_pct'] ); ?>%</li>
						<?php endif; ?>
						<?php if ( ! empty( $hld['lock_in_summary'] ) ) : ?>
							<li><strong>Lock-in summary:</strong> <?php echo esc_html( $hld['lock_in_summary'] ); ?></li>
						<?php endif; ?>
					</ul>
				</div>
			<?php endif; ?>

			<?php
			// 5. Growth plans
			$gp = $company_profile['growth_plans'] ?? null;
			if ( $is_verified( $gp ) && ( ! empty( $gp['objects_of_issue'] ) || ! empty( $gp['expansion_plans'] ) ) ) : ?>
				<div class="ipob-profile-growth" style="margin-bottom:16px; padding-top:12px; border-top:1px solid var(--border-light);">
					<h3 style="font-size:15px; font-weight:700; margin:0 0 8px;">Objects of the issue &amp; expansion plans</h3>
					<?php if ( ! empty( $gp['objects_of_issue'] ) && is_array( $gp['objects_of_issue'] ) ) : ?>
						<p style="font-size:13.5px; font-weight:600; margin:0 0 4px;">Use of proceeds:</p>
						<ul style="margin:0 0 8px 20px; padding:0; font-size:13.5px; line-height:1.5;">
							<?php foreach ( $gp['objects_of_issue'] as $obj ) : ?>
								<li><?php echo esc_html( $obj ); ?></li>
							<?php endforeach; ?>
						</ul>
					<?php endif; ?>
					<?php if ( ! empty( $gp['expansion_plans'] ) ) : ?>
						<p style="font-size:13.5px; line-height:1.5; margin:0;"><strong>Business expansion:</strong> <?php echo esc_html( $gp['expansion_plans'] ); ?></p>
					<?php endif; ?>
				</div>
			<?php endif; ?>

			<?php
			// 6. Peers
			$peers = $company_profile['peers'] ?? null;
			if ( ! empty( $peers ) && is_array( $peers ) ) : ?>
				<div class="ipob-profile-peers" style="margin-bottom:16px; padding-top:12px; border-top:1px solid var(--border-light);">
					<h3 style="font-size:15px; font-weight:700; margin:0 0 8px;">Listed industry peers</h3>
					<ul style="list-style:none; padding:0; margin:0; font-size:13.5px; line-height:1.6;">
						<?php foreach ( $peers as $peer ) : ?>
							<?php
							$p_name = is_array( $peer ) ? ( $peer['name'] ?? '' ) : (string) $peer;
							$p_link = is_array( $peer ) ? ( $peer['link'] ?? '' ) : '';
							if ( '' === $p_name ) continue;
							?>
							<li>
								&bull; <?php if ( ! empty( $p_link ) ) : ?><a href="<?php echo esc_url( $p_link ); ?>" class="ipo-hub-link"><?php echo esc_html( $p_name ); ?></a><?php else : echo esc_html( $p_name ); endif; ?>
							</li>
						<?php endforeach; ?>
					</ul>
				</div>
			<?php endif; ?>

			<?php
			// 7. Risks
			$risks = $company_profile['risks'] ?? null;
			if ( ! empty( $risks ) && is_array( $risks ) ) : ?>
				<div class="ipob-profile-risks" style="margin-bottom:16px; padding-top:12px; border-top:1px solid var(--border-light);">
					<h3 style="font-size:15px; font-weight:700; margin:0 0 8px;">Key risk factors (from offer document)</h3>
					<ul style="margin:0 0 8px 20px; padding:0; font-size:13.5px; line-height:1.5;">
						<?php foreach ( $risks as $risk ) : ?>
							<li><?php echo esc_html( $risk ); ?></li>
						<?php endforeach; ?>
					</ul>
				</div>
			<?php endif; ?>

			<?php
			// 8. What this means for you
			$takeaways = $company_profile['retail_takeaways'] ?? null;
			if ( ! empty( $takeaways ) && is_array( $takeaways ) ) : ?>
				<div class="ipob-profile-takeaways" style="margin-bottom:16px; padding:12px; background:var(--bg-page); border-radius:8px;">
					<h3 style="font-size:14px; font-weight:700; margin:0 0 6px;">What this means for retail applicants</h3>
					<ul style="margin:0 0 0 18px; padding:0; font-size:13px; line-height:1.5;">
						<?php foreach ( $takeaways as $item ) : ?>
							<li><?php echo esc_html( $item ); ?></li>
						<?php endforeach; ?>
					</ul>
					<p style="font-size:11px; color:var(--text-muted); margin:6px 0 0;">Factual checklist points for applicant information; does not constitute investment advice.</p>
				</div>
			<?php endif; ?>

			<?php if ( ! empty( $company_profile['sources_line'] ) ) : ?>
				<p class="post-meta-date" style="margin:12px 0 0;"><?php echo esc_html( $company_profile['sources_line'] ); ?></p>
			<?php elseif ( ! empty( $company_profile['verified_on'] ) ) : ?>
				<p class="post-meta-date" style="margin:12px 0 0;">Source: offer document (RHP/DRHP) filed with SEBI/exchange; facts checked <?php echo esc_html( ipob_short_date( $company_profile['verified_on'] ) ); ?>.</p>
			<?php endif; ?>
		</section>
	<?php endif; ?>

	<!-- 4. SUBSCRIBE-TO-UPDATES (after dates strip + key facts, NOT before) -->
	<?php if ( function_exists( 'ipob_hubs_follow_block' ) ) { echo ipob_hubs_follow_block( 'Follow ' . $term_name . ' updates' ); } ?>

	<!-- 5. RESERVATION / QUOTA TABLE -->
	<?php $reservation = $get( 'reservation' ); ?>
	<?php if ( is_array( $reservation ) && $reservation ) : ?>
	<div class="hero-card" id="reservation" style="margin-bottom:24px; padding:16px; overflow-x:auto;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Reservation / quota</h2>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<thead><tr><th style="text-align:left; padding:6px 8px;">Category</th><th style="text-align:right; padding:6px 8px;">%</th><?php if ( array_filter( (array) $reservation, function ( $v ) { return is_array( $v ) && ! empty( $v['shares'] ); } ) ) : ?><th style="text-align:right; padding:6px 8px;">Shares</th><?php endif; ?></tr></thead>
			<tbody>
			<?php foreach ( $reservation as $k => $v ) : ?>
				<?php if ( is_array( $v ) ) : ?>
					<?php $pct = (string) ( $v['percent'] ?? $v['value'] ?? '' ); ?>
					<?php if ( '' === $pct || '0' === $pct ) continue; ?>
					<tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $v['label'] ?? $v['category'] ?? $k ); ?></td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light); text-align:right;" class="tnum"><?php echo esc_html( false === strpos( $pct, '%' ) ? $pct . '%' : $pct ); ?></td><?php if ( ! empty( $v['shares'] ) ) : ?><td style="padding:6px 8px; border-bottom:1px solid var(--border-light); text-align:right;" class="tnum"><?php echo esc_html( number_format_i18n( (int) $v['shares'] ) ); ?></td><?php endif; ?></tr>
				<?php else : ?>
					<?php if ( '' === (string) $v || '0' === (string) $v ) continue; ?>
					<tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $k ); ?></td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light); text-align:right;" class="tnum"><?php echo esc_html( false === strpos( (string) $v, '%' ) ? (string) $v . '%' : (string) $v ); ?></td></tr>
				<?php endif; ?>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Source: RHP, as filed.</p>
	</div>
	<?php endif; ?>

	<!-- 6. GMP BOX + SUBSCRIPTION BOX (A5: API GMP, honest age formatting, hidden for listed rows) -->
	<?php
	// Determine GMP freshness (>48 hours gets 'Last updated <date>')
	$gmp_ts = ! empty( $gmp_updated ) ? strtotime( $gmp_updated ) : 0;
	$is_gmp_stale = ( $gmp_ts > 0 && ( time() - $gmp_ts ) > 48 * HOUR_IN_SECONDS );
	if ( $is_gmp_stale ) {
		$gmp_time_formatted = 'Last updated ' . ( function_exists( 'ipob_ist_format' ) ? ipob_ist_format( $gmp_updated, 'j M' ) : date( 'j M', $gmp_ts ) );
	} elseif ( $gmp_ts > 0 ) {
		$gmp_time_formatted = 'Updated ' . ( function_exists( 'ipob_format_gmp_time' ) ? ipob_format_gmp_time( $gmp_updated ) : $gmp_updated );
	} else {
		$gmp_time_formatted = '';
	}
	?>
	<div style="display:grid; grid-template-columns:repeat(2, 1fr); gap:16px; margin-bottom:24px;">
		<div class="hero-card" id="gmp" style="padding:16px;">
			<?php if ( $is_listed ) : ?>
				<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Listing Result</h2>
				<?php if ( '' !== (string) $listing_close && null !== $listing_close ) :
					$gain_str = '';
					if ( null !== $listing_gain_pct && '' !== (string) $listing_gain_pct ) {
						$f_gain = (float) $listing_gain_pct;
						$gain_str = ' (' . ( $f_gain >= 0 ? '+' : '' ) . number_format( $f_gain, 2 ) . '%)';
					}
					$gain_color = ( isset( $f_gain ) && $f_gain < 0 ) ? 'var(--color-loss, #dc2626)' : 'var(--color-gain)';
				?>
					<div style="font-size:22px; font-weight:700; color:<?php echo esc_attr( $gain_color ); ?>;">₹<?php echo esc_html( $listing_close . $gain_str ); ?></div>
					<div class="post-meta-date" style="margin-top:6px;">Debut Close<?php if ( $listing_date ) : ?> &middot; Listed <?php echo esc_html( $fmt( $listing_date ) ); ?><?php endif; ?></div>
					<p style="font-size:12px; margin:8px 0 0;">Grey-market quotes conclude upon listing. View debut performance on <a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">Listed IPOs</a>.</p>
				<?php else : ?>
					<div style="font-size:16px; font-weight:600; color:var(--text-muted); margin:6px 0;">Trading closed (Listed)</div>
					<p style="font-size:12px; margin:8px 0 0;">Grey-market quotes conclude upon listing. View debut gain on <a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">Listed IPOs</a>.</p>
				<?php endif; ?>
			<?php else : ?>
				<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;"><?php echo esc_html( function_exists( 'ipob_gmp_provenance_label' ) ? ipob_gmp_provenance_label( $sources_n, $gmp_updated ) : 'Unofficial GMP' ); ?></h2>
				<div style="font-size:22px; font-weight:700; color:var(--color-gain);"><?php echo esc_html( $gmp_text ); ?></div>
				<?php if ( $gmp_time_formatted ) : ?>
					<div class="post-meta-date" style="margin-top:6px;"><?php echo esc_html( $gmp_time_formatted ); ?></div>
				<?php endif; ?>
				<p style="font-size:12px; margin:8px 0 0;">Grey-market premium is unofficial and not regulated; not a listing price forecast. <a href="<?php echo esc_url( home_url( '/gmp/' ) ); ?>">GMP glossary</a>.</p>
			<?php endif; ?>
		</div>
		<div class="hero-card" id="subscription" style="padding:16px;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Subscription</h2>
			<div style="font-size:<?php echo ( 'Bidding data appears after day 1' === $subscription_text ) ? '15px; font-weight:600; color:var(--text-muted);' : '22px; font-weight:700;'; ?>"><?php echo esc_html( $subscription_text ); ?></div>
			<p style="font-size:12px; margin:8px 0 0;">
				<?php if ( $is_open ) : ?>
					Live subscription<?php if ( ! empty( $live['gmp_updated'] ) || ! empty( $live['last_updated'] ) ) : ?>, updated <?php echo esc_html( $live['gmp_updated'] ?? $live['last_updated'] ); ?><?php endif; ?>.
				<?php else : ?>
					Based on final bid counts published by the exchange after the issue closes.
				<?php endif; ?>
			</p>
		</div>
	</div>

	<!-- 7. ALLOTMENT BOX -->
	<section class="hero-card" id="allotment" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Allotment</h2>
		<p style="font-size:14px; margin:0 0 8px;">
			Allotment basis is announced by the registrar after bidding closes
			<?php if ( $close_date ) : ?> (on <?php echo esc_html( $fmt( $close_date ) ); ?>)<?php endif; ?>.
			Check your status on the <a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>">allotment page</a>.
		</p>
		<?php
		$allot_date     = (string) $f( 'allotment_date' );
		$allot_expected = (string) $f( 'allotment_date_expected' );
		?>
		<?php if ( '' !== $allot_date ) : ?>
			<p class="post-meta-date" style="margin:0;">Allotment date: <?php echo esc_html( $fmt( $allot_date ) ); ?></p>
		<?php elseif ( '' !== $allot_expected ) : ?>
			<p class="post-meta-date" style="margin:0;">Expected around <?php echo esc_html( $fmt( $allot_expected ) ); ?> <span class="expected-tag" style="font-size:11px; font-weight:600; color:var(--text-muted);">(Expected)</span></p>
		<?php endif; ?>
	</section>

	<!-- 8. ABOUT + FINANCIALS -->
	<?php $brief = $get( 'brief' ); ?>
	<?php $brief_date = (string) $meta( 'brief_updated', '' ); ?>
	<?php $financials = $get( 'financials' ); ?>
	<?php $objects = $get( 'objects' ); ?>
	<?php $documents = $get( 'documents' ); ?>
	<?php
	// Extract RHP/DRHP URL for the "summary being prepared" fallback
	$rhp_url = '';
	if ( is_array( $documents ) ) {
		foreach ( $documents as $label => $url ) {
			if ( is_string( $url ) && preg_match( '#^https?://#i', $url ) && preg_match( '/rhp|drhp|prospectus/i', (string) $label ) ) {
				$rhp_url = $url; break;
			}
		}
	}
	if ( '' === $rhp_url && is_array( $documents ) ) {
		foreach ( $documents as $label => $url ) {
			if ( is_string( $url ) && preg_match( '#^https?://#i', $url ) ) {
				$rhp_url = $url; break;
			}
		}
	}
	?>
	<?php if ( ! $about_rendered && is_string( $brief ) && '' !== $brief ) : ?>
	<section class="hero-card" id="about" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">About <?php echo esc_html( $term_name ); ?></h2>
		<div style="font-size:15px; line-height:1.65;"><?php echo function_exists( 'ipob_glossary_autolink' ) ? ipob_glossary_autolink( wp_kses_post( wpautop( $brief ) ) ) : wp_kses_post( wpautop( $brief ) ); ?></div>
		<?php if ( $brief_date ) : ?><p class="post-meta-date" style="margin:8px 0 0;">Updated on <?php echo esc_html( ipob_short_date( $brief_date ) ); ?></p><?php endif; ?>
	</section>
	<?php elseif ( ! $about_rendered ) : ?>
	<?php
	// N36-2 Item 5: Factual summary built from known API fields
	$about_sentences = array();
	$board_str = 'sme' === strtolower( (string) $hub_board ) ? 'SME' : 'Mainboard';
	$co_fmt = function_exists( 'ipob_format_company_title' ) ? ipob_format_company_title( $company_name ) : $company_name;

	$s1_parts = array();
	$s1_parts[] = esc_html( $co_fmt ) . ' is a ' . esc_html( $board_str ) . ' IPO';
	if ( ! empty( $issue_size ) && '—' !== $issue_size ) {
		$s1_parts[] = 'with an issue size of ₹' . esc_html( $issue_size ) . ' crore';
	}
	if ( ! empty( $price_band ) && '—' !== $price_band ) {
		$s1_parts[] = 'and a price band of ' . esc_html( function_exists( 'ipob_format_price_band_display' ) ? ipob_format_price_band_display( $price_band ) : $price_band );
		if ( $lot_size > 0 ) {
			$s1_parts[] = '(lot size of ' . number_format( $lot_size ) . ' shares)';
		}
	}
	if ( count( $s1_parts ) > 1 ) {
		$about_sentences[] = implode( ' ', $s1_parts ) . '.';
	}

	if ( ! empty( $open_date ) && ! empty( $close_date ) ) {
		$about_sentences[] = 'The public issue is open for bidding from ' . esc_html( $fmt( $open_date ) ) . ' to ' . esc_html( $fmt( $close_date ) ) . '.';
	} elseif ( ! empty( $open_date ) ) {
		$about_sentences[] = 'The issue opens on ' . esc_html( $fmt( $open_date ) ) . '.';
	}

	if ( ! $is_listed && null !== $gmp && '' !== $gmp && '—' !== $gmp ) {
		$about_sentences[] = 'As per market tracking, the unofficial GMP is ₹' . esc_html( function_exists( 'ipob_gmp_text' ) ? ipob_gmp_text( $gmp ) : $gmp ) . ( ! empty( $gmp_updated ) ? ' (updated ' . esc_html( $gmp_updated ) . ')' : '' ) . '.';
	} elseif ( $is_listed && '' !== (string) $listing_close && null !== $listing_close ) {
		$gain_str = '';
		if ( null !== $listing_gain_pct && '' !== (string) $listing_gain_pct ) {
			$f_gain = (float) $listing_gain_pct;
			$gain_str = ' (' . ( $f_gain >= 0 ? '+' : '' ) . number_format( $f_gain, 2 ) . '%)';
		}
		$about_sentences[] = 'The shares listed on ' . ( $listing_date ? esc_html( $fmt( $listing_date ) ) : 'debut' ) . ' at a close of ₹' . esc_html( $listing_close . $gain_str ) . '.';
	}

	$factual_summary = implode( ' ', $about_sentences );
	?>
	<?php if ( ! empty( $factual_summary ) ) : ?>
	<section class="hero-card" id="about" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">About <?php echo esc_html( $company_name ); ?></h2>
		<p style="font-size:15px; line-height:1.65; margin:0;">
			<?php echo function_exists( 'ipob_glossary_autolink' ) ? ipob_glossary_autolink( $factual_summary ) : esc_html( $factual_summary ); ?>
			<?php if ( $rhp_url ) : ?> <a href="<?php echo esc_url( $rhp_url ); ?>" rel="nofollow noopener" target="_blank" style="text-decoration:underline;">Read official DRHP/RHP</a>.<?php endif; ?>
		</p>
	</section>
	<?php endif; ?>
	<?php endif; ?>

	<?php if ( is_array( $financials ) && ! empty( $financials['rows'] ) ) : ?>
	<section class="hero-card" id="financials" style="margin-bottom:24px; overflow-x:auto;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Financials (restated)</h2>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<thead><tr><?php foreach ( (array) $financials['columns'] as $c ) : ?><th style="text-align:left; padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $c ); ?></th><?php endforeach; ?></tr></thead>
			<tbody>
			<?php foreach ( (array) $financials['rows'] as $row ) : ?>
				<tr><?php foreach ( (array) $row as $i => $cell ) : ?><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="<?php echo 0 === $i ? '' : 'tnum'; ?>"><?php echo esc_html( $cell ); ?></td><?php endforeach; ?></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Source: RHP.</p>
	</section>
	<?php endif; ?>

	<?php if ( is_array( $objects ) && $objects ) : ?>
	<section class="hero-card" id="objects" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Objects of the issue</h2>
		<ul style="margin:0; padding-left:20px; font-size:15px; line-height:1.6;">
			<?php foreach ( (array) $objects as $o ) : ?><li><?php echo esc_html( is_array( $o ) ? ( $o['text'] ?? '' ) : $o ); ?></li><?php endforeach; ?>
		</ul>
	</section>
	<?php endif; ?>

	<!-- 9. DOCUMENTS (section rendered conditionally) -->
	<?php if ( ! empty( $valid_docs ) ) : ?>
	<section class="hero-card" id="documents" style="margin-bottom:24px; padding:20px;">
		<div style="display:flex; align-items:baseline; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:14px;">
			<h2 style="font-size:17px; font-weight:700; margin:0;">📄 Official Filings &amp; Regulatory Documents</h2>
			<span class="post-meta-date" style="font-size:12px;">Direct links to regulatory repositories (SEBI, NSE, BSE, Registrars)</span>
		</div>
		<div class="ipob-table-wrapper" style="overflow-x:auto;">
			<table class="ipob-table" style="width:100%; border-collapse:collapse; font-size:14px;">
				<thead>
					<tr style="text-align:left; border-bottom:1px solid var(--border-color);">
						<th style="padding:10px 12px;">Document Name</th>
						<th style="padding:10px 12px;">Filed Date</th>
						<th style="padding:10px 12px;">Type &amp; Size</th>
						<th style="padding:10px 12px;">Source</th>
						<th style="padding:10px 12px; text-align:right;">Action</th>
					</tr>
				</thead>
				<tbody>
					<?php foreach ( $valid_docs as $doc ) : ?>
					<?php
					$d_name   = $doc['name'] ?? 'Offer Document';
					$d_url    = $doc['url'] ?? '';
					$d_date   = ! empty( $doc['filed_date'] ) ? $doc['filed_date'] : '—';
					$d_type   = $doc['file_type'] ?? 'PDF';
					$d_size   = ! empty( $doc['file_size'] ) ? ( ' • ' . $doc['file_size'] ) : '';
					$d_type_size = $d_type . $d_size;
					$d_source = ! empty( $doc['source'] ) ? $doc['source'] : 'SEBI';
					$source_cls = strtolower( preg_replace( '/[^a-z0-9]+/', '-', $d_source ) );
					?>
					<tr style="border-top:1px solid var(--border-light);">
						<td style="padding:12px;"><strong><?php echo esc_html( $d_name ); ?></strong></td>
						<td style="padding:12px;" class="tnum"><?php echo esc_html( $d_date ); ?></td>
						<td style="padding:12px;" class="tnum"><?php echo esc_html( $d_type_size ); ?></td>
						<td style="padding:12px;">
							<span class="badge-board <?php echo esc_attr( $source_cls ); ?>"><?php echo esc_html( $d_source ); ?></span>
						</td>
						<td style="padding:12px; text-align:right;">
							<a href="<?php echo esc_url( $d_url ); ?>" class="btn-auth-header" target="_blank" rel="nofollow noopener" style="display:inline-block; padding:6px 14px; font-size:13px; text-decoration:none; background:var(--brand-accent); color:#ffffff; border-radius:6px; font-weight:600;">
								Download PDF ↗
							</a>
						</td>
					</tr>
					<?php endforeach; ?>
				</tbody>
			</table>
		</div>
		<p class="post-meta-date" style="margin:12px 0 0; font-size:12px; line-height:1.4;">
			Links point directly to the original regulatory repository. Official documents are never hosted or modified on our servers.
		</p>
	</section>
	<?php endif; ?>

	<!-- 10. FAQ + TERMS USED ON THIS PAGE -->
	<?php
	$faq = array();
	if ( '' !== $price_band || $lot_size > 0 ) {
		$faq[] = array( 'q' => 'What is the price band and lot size?', 'a' => ( '' !== $price_band ? 'The price band is ' . $price_band . ' per share' : 'The price band is yet to be announced' ) . ( $lot_size > 0 ? ', and one lot is ' . number_format_i18n( $lot_size ) . ' shares.' : '.' ) );
	}
	if ( '' !== $open_date && '' !== $close_date ) {
		$faq[] = array( 'q' => 'When does the issue open and close?', 'a' => 'Bidding runs ' . $fmt( $open_date ) . ' to ' . $fmt( $close_date ) . '.' );
	}
	if ( '' !== $listing_date ) {
		$faq[] = array( 'q' => 'When does it list?', 'a' => 'The listing date is ' . $fmt( $listing_date ) . '.' );
	} elseif ( '' !== $listing_date_expected ) {
		$faq[] = array( 'q' => 'When does it list?', 'a' => 'The expected listing date is ' . $fmt( $listing_date_expected ) . ' (Expected).' );
	}
	if ( '' !== $allotment_date ) {
		$faq[] = array( 'q' => 'When is allotment finalised?', 'a' => 'Allotment is finalised on ' . $fmt( $allotment_date ) . '.' );
	} elseif ( '' !== $allotment_date_expected ) {
		$faq[] = array( 'q' => 'When is allotment finalised?', 'a' => 'Allotment is expected around ' . $fmt( $allotment_date_expected ) . ' (Expected).' );
	}
	$faq[] = array( 'q' => 'How do I apply?', 'a' => 'Apply through your UPI-enabled bank app or ASBA with your broker; the application money is blocked in your account and debited only after allotment is finalised.' );
	$faq[] = array( 'q' => 'Is the GMP official?', 'a' => 'No. The grey-market premium is quoted outside the exchanges and is not regulated; it is not a forecast of the listing price.' );
	?>
	<div class="hero-card" id="faq" style="margin:24px 0; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Frequently asked questions</h2>
		<?php foreach ( $faq as $q ) : ?>
			<?php
			$a_content = wp_kses_post( $q['a'] );
			$a_autolinked = function_exists( 'ipob_glossary_autolink' ) ? ipob_glossary_autolink( $a_content ) : $a_content;
			?>
			<details><summary><strong><?php echo esc_html( $q['q'] ); ?></strong></summary><div style="margin:8px 0 0; font-size:14px; line-height:1.6;"><?php echo $a_autolinked; ?></div></details>
		<?php endforeach; ?>
	</div>

	<?php
	// N36-2 Item 6: "Terms used on this page" strip: board-aware and capped at 7
	$candidate_slugs = array(
		'lot-size'     => 'Lot size',
		'price-band'   => 'Price band',
		'gmp'          => 'GMP',
		'asba'         => 'ASBA',
		'allotment'    => 'Allotment',
		'sme-ipo'      => 'SME IPO',
		'market-maker' => 'Market maker',
	);
	$is_sme_hub = ( 'sme' === strtolower( (string) $hub_board ) );
	$valid_term_chips = array();
	$terms_count = 0;
	foreach ( $candidate_slugs as $c_slug => $c_name ) {
		// Mainboard IPOs must not show "SME IPO" or "Market maker"
		if ( ! $is_sme_hub && in_array( $c_slug, array( 'sme-ipo', 'market-maker' ), true ) ) {
			continue;
		}
		if ( $terms_count < 7 ) {
			$valid_term_chips[] = array(
				'slug' => $c_slug,
				'name' => $c_name,
				'url'  => home_url( '/glossary/' . $c_slug . '/' ),
			);
			$terms_count++;
		}
	}
	if ( ! empty( $valid_term_chips ) ) : ?>
	<div class="hero-card" id="terms" style="margin-bottom:24px; padding:12px 16px;">
		<div style="font-size:13px; color:var(--text-muted); margin-bottom:6px; font-weight:600;">Terms used on this page:</div>
		<div class="ipob-hub-glossary-chips" style="display:flex; flex-wrap:wrap; gap:8px;">
			<?php foreach ( $valid_term_chips as $chip ) : ?>
				<a class="ipob-glossary-chip" href="<?php echo esc_url( $chip['url'] ); ?>" data-term="<?php echo esc_attr( $chip['slug'] ); ?>" style="display:inline-block; padding:4px 12px; background:var(--accent-soft, rgba(13,148,136,.12)); color:var(--brand-accent, #0d9488); border-radius:12px; font-size:12px; text-decoration:none; font-weight:500;">
					<?php echo esc_html( $chip['label'] ); ?>
				</a>
			<?php endforeach; ?>
		</div>
	</div>
	<?php endif; ?>

	<!-- FAQ JSON-LD — must match visible FAQ exactly -->
	<?php if ( function_exists( 'ipob_hub_faq_json_ld' ) ) : ?>
		<?php echo ipob_hub_faq_json_ld( $faq ); ?>
	<?php endif; ?>

	<!-- Stray initials/logo block removed per N33 §3 -->

	<!-- Lot calculator + cost table -->
	<?php
	$slug_base = preg_replace( '/-ipo$/', '', (string) $meta( 'slug', sanitize_title( $term_name ) ) );
	$costs = function_exists( 'ipob_lot_costs' ) ? ipob_lot_costs( $lot_size, $price_band ) : array();
	$history = function_exists( 'ipob_gmp_history' ) ? ipob_gmp_history( $slug_base ) : array();
	$related = array();
	if ( class_exists( 'IPOB_Data' ) ) {
		foreach ( (array) IPOB_Data::get_merged_snapshot() as $rel ) {
				if ( function_exists( 'ipob_match_key' ) && ipob_match_key( $rel['name'] ?? '' ) === ipob_match_key( $term_name ) ) continue;
				if ( strtolower( (string) ( $rel['board'] ?? '' ) ) === strtolower( (string) $hub_board ) ) $related[] = $rel;
			if ( count( $related ) >= 4 ) break;
		}
	}
	?>
	<?php if ( $lot_size > 0 && $upper > 0 ) : ?>
	<section class="hero-card" id="calculator" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Lot calculator</h2>
		<p style="font-size:14px; margin:0;">
			One lot = <strong><?php echo esc_html( number_format_i18n( $lot_size ) ); ?> shares</strong>
			× ₹<?php echo esc_html( $upper ); ?> = <strong><?php echo esc_html( function_exists( "ipob_format_indian_currency" ) ? ipob_format_indian_currency( $lot_size * $upper ) : ( "₹" . number_format_i18n( $lot_size * $upper ) ) ); ?></strong> at the upper band.
		</p>
		<p class="post-meta-date" style="margin-top:8px;">Issue size: <?php echo esc_html( $issue_size_formatted ); ?></p>
	</section>
	<?php else : ?>
	<section class="hero-card" id="calculator" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Lot calculator</h2>
		<p style="font-size:14px; margin:0;">The lot calculator appears once the lot size and price band are published. Issue size: <?php echo esc_html( $issue_size_formatted ); ?></p>
	</section>
	<?php endif; ?>

	<?php if ( $costs ) : ?>
	<section class="hero-card" id="cost" style="margin-bottom:24px; overflow-x:auto;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">What will it cost me?</h2>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<thead><tr><th style="text-align:left; padding:6px 8px;">Application</th><th style="text-align:left; padding:6px 8px;">Lots</th><th style="text-align:left; padding:6px 8px;">Shares</th><th style="text-align:left; padding:6px 8px;">Amount at upper band</th></tr></thead>
			<tbody>
			<?php foreach ( $costs as $c ) : ?>
				<tr><td style="padding:6px 8px;"><?php echo esc_html( $c['label'] ); ?></td><td style="padding:6px 8px;" class="tnum"><?php echo esc_html( number_format_i18n( $c['lots'] ) ); ?></td><td style="padding:6px 8px;" class="tnum"><?php echo esc_html( number_format_i18n( $c['shares'] ) ); ?></td><td style="padding:6px 8px;" class="tnum"><?php echo esc_html( function_exists( "ipob_format_indian_currency" ) ? ipob_format_indian_currency( $c['amount'] ) : ( "₹" . number_format_i18n( $c['amount'] ) ) ); ?></td></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Computed from the lot size and the upper band. NII floors are the SEBI ICDR thresholds (₹2 lakh and ₹10 lakh).</p>
	</section>
	<?php endif; ?>

	<?php
	$has_real_quote = false;
	if ( ! empty( $history ) ) {
		foreach ( $history as $h ) {
			$val = is_array( $h ) ? ( $h['gmp'] ?? $h['price'] ?? null ) : $h;
			$clean = str_replace( array( '₹', ',', ' ' ), '', (string) $val );
			if ( (float) $clean > 0 ) {
				$has_real_quote = true;
				break;
			}
		}
	}
	?>
	<?php if ( ! $is_listed && $history && $has_real_quote ) : ?>
	<section class="hero-card" id="gmp-history" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px; padding:0 16px;">GMP history (unofficial)</h2>
		<?php echo function_exists( 'ipob_gmp_sparkline' ) ? ipob_gmp_sparkline( $history ) : ''; ?>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px; margin-top:8px;">
			<thead><tr><th style="text-align:left; padding:6px 8px;">Date</th><th style="text-align:left; padding:6px 8px;">GMP</th></tr></thead>
			<tbody>
			<?php foreach ( array_slice( array_reverse( $history ), 0, 10 ) as $h ) : ?>
				<tr><td style="padding:6px 8px;"><?php echo esc_html( ipob_short_date( $h['date'] ?? '' ) ); ?></td><td style="padding:6px 8px;" class="tnum">₹<?php echo esc_html( $h['gmp'] ?? '' ); ?></td></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0; padding:0 16px;">Our own tracked quotes. Grey-market premium is unofficial and not an exchange price.</p>
	</section>
	<?php endif; ?>

	<?php if ( $related ) : ?>
	<section class="hero-card" id="related" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Related IPOs (<?php echo esc_html( 'sme' === strtolower( $hub_board ) ? 'SME' : 'Mainboard' ); ?>)</h2>
		<ul style="margin:0; padding-left:18px; line-height:1.9; font-size:14px;">
			<?php foreach ( $related as $rel ) : ?>
				<li><?php echo ipob_hub_link_html( $rel['name'] ?? '', $rel['slug'] ?? '' ); ?> <span class="post-meta-date"><?php echo esc_html( ipob_status_label( $rel ) ); ?></span></li>
			<?php endforeach; ?>
		</ul>
	</section>
	<?php endif; ?>

	<?php
	// Strengths / Risks, Valuation / KPIs, Peers
	$strengths = $get( 'strengths' );
	$risks     = $get( 'risks' );
	$valuation = $get( 'valuation' );
	$kpi       = $get( 'kpi' );
	$lead      = (string) $meta( 'lead_manager', '' );
	$peers     = $get( 'peers' );
	?>
	<?php if ( ( is_array( $strengths ) && $strengths ) || ( is_array( $risks ) && $risks ) ) : ?>
	<section class="hero-card" style="margin-bottom:24px; display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:18px;">
		<?php if ( is_array( $strengths ) && $strengths ) : ?>
		<div><h3 style="font-size:14px; font-weight:700; margin:0 0 8px;">Strengths</h3>
			<ul style="margin:0; padding-left:18px; font-size:14px; line-height:1.7;"><?php foreach ( $strengths as $v ) : ?><li><?php echo esc_html( is_array( $v ) ? ( $v['text'] ?? '' ) : $v ); ?></li><?php endforeach; ?></ul></div>
		<?php endif; ?>
		<?php if ( is_array( $risks ) && $risks ) : ?>
		<div><h3 style="font-size:14px; font-weight:700; margin:0 0 8px;">Risks</h3>
			<ul style="margin:0; padding-left:18px; font-size:14px; line-height:1.7;"><?php foreach ( $risks as $v ) : ?><li><?php echo esc_html( is_array( $v ) ? ( $v['text'] ?? '' ) : $v ); ?></li><?php endforeach; ?></ul></div>
		<?php endif; ?>
	</section>
	<?php endif; ?>

	<?php if ( ( is_array( $valuation ) && $valuation ) || ( is_array( $kpi ) && $kpi ) ) : ?>
	<section class="hero-card" style="margin-bottom:24px; overflow-x:auto;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Valuation and KPIs</h2>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<tbody>
			<?php foreach ( array_merge( (array) $valuation, (array) $kpi ) as $k => $v ) : if ( is_array( $v ) ) { $v = $v['value'] ?? ''; } ?>
				<?php if ( '' === (string) $v ) { continue; } ?>
				<tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $k ); ?></td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="tnum"><?php echo esc_html( (string) $v ); ?></td></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Source: RHP, when stated.</p>
	</section>
	<?php endif; ?>

	<?php if ( $lead ) : ?><p id="lead-manager" class="post-meta-date" style="margin:0 0 14px;">Lead manager: <?php echo esc_html( $lead ); ?></p><?php endif; ?>

	<?php if ( is_array( $peers ) && $peers ) : ?>
	<section class="hero-card" id="peers" style="margin-bottom:24px; padding:16px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Peers</h2>
		<ul style="margin:0; padding-left:18px; line-height:1.9; font-size:14px;">
			<?php foreach ( $peers as $peer ) : ?>
				<li><?php echo ipob_hub_link_html( is_array( $peer ) ? ( $peer['name'] ?? '' ) : $peer, is_array( $peer ) ? ( $peer['slug'] ?? '' ) : '' ); ?></li>
			<?php endforeach; ?>
		</ul>
	</section>
	<?php endif; ?>

	<!-- Latest updates / news timeline -->
	<?php
	$per_page = 30;
	$paged    = max( 1, (int) get_query_var( 'paged' ) );
	$args     = array(
		'post_type'      => 'post',
		'post_status'    => 'publish',
		'posts_per_page' => $per_page,
		'paged'          => $paged,
		'orderby'        => 'date',
		'order'          => 'DESC',
	);
	if ( 'term' === $hub_type && $hub_id ) {
		$args['tax_query'] = array( array( 'taxonomy' => 'ipob_ipo', 'field' => 'term_id', 'terms' => $hub_id ) );
	} else {
		$args['meta_key']   = '_ipob_ipo_slug';
		$args['meta_value'] = (string) $meta( 'slug' ) ?: sanitize_title( $term_name ) . '-ipo';
	}
	$q     = new WP_Query( $args );
	$total = (int) $q->found_posts;
	?>
	<div id="timeline"></div>
	<div id="news"></div>
	<div class="section-title-row" style="margin-bottom:16px;">
		<h2 class="section-title">Latest updates</h2>
		<span class="post-meta-date"><?php echo (int) $total; ?> update<?php echo 1 === $total ? '' : 's'; ?></span>
	</div>

	<?php if ( ! $q->have_posts() ) : ?>
		<div class="empty-state-box"><p>No updates yet. The first dated update for this issue appears here as soon as it is published.</p></div>
	<?php else : ?>
		<?php $latest = $q->posts[0]; ?>
		<div class="hero-card" style="margin-bottom:20px; border-left:4px solid var(--brand-accent);">
			<span class="badge-teal">Latest update</span>
			<h3 class="ipo-name" style="font-size:18px; margin:8px 0 6px;">
				<a href="<?php echo esc_url( get_permalink( $latest ) ); ?>"><?php echo esc_html( get_the_title( $latest ) ); ?></a>
			</h3>
			<p style="font-size:14px; color:var(--text-muted); margin:0;">
				<?php echo esc_html( wp_trim_words( wp_strip_all_tags( '' !== $latest->post_excerpt ? $latest->post_excerpt : $latest->post_content ), 30 ) ); ?>
			</p>
			<div class="post-meta-date" style="margin-top:6px;"><?php echo esc_html( get_the_date( 'j M Y', $latest ) ); ?></div>
		</div>

		<?php
		$groups = array();
		foreach ( $q->posts as $u ) {
			$groups[ get_the_date( 'Y-m-d', $u ) ][] = $u;
		}
		$jump   = '';
		$blocks = '';
		$n      = 0;
		foreach ( $groups as $day => $posts ) {
			$label = wp_date( 'j M Y', strtotime( $day ) );
			$jump .= '<li><a href="#day-' . esc_attr( $day ) . '">' . esc_html( $label ) . ' (' . count( $posts ) . ')</a></li>';
			$items = '';
			foreach ( $posts as $u ) {
				$items .= '<li class="ipob-tl-item"><time class="post-meta-date" datetime="' . esc_attr( get_the_date( 'c', $u ) ) . '">' . esc_html( get_the_date( 'j M Y', $u ) ) . '</time> &middot; '
					. '<strong><a href="' . esc_url( get_permalink( $u ) ) . '">' . esc_html( get_the_title( $u ) ) . '</a></strong>'
					. '<p style="margin:4px 0 0; font-size:14px; color:var(--text-muted);">' . esc_html( wp_trim_words( wp_strip_all_tags( '' !== $u->post_excerpt ? $u->post_excerpt : $u->post_content ), 24 ) ) . '</p></li>';
			}
			if ( 0 === $n ) {
				$blocks .= '<section class="ipob-tl-day" id="day-' . esc_attr( $day ) . '"><h3 class="ipob-tl-date">' . esc_html( $label ) . '</h3><ul class="ipob-tl-list" style="list-style:none; padding:0; margin:0;">' . $items . '</ul></section>';
			} else {
				$blocks .= '<details class="ipob-tl-day" id="day-' . esc_attr( $day ) . '"><summary><h3 class="ipob-tl-date" style="display:inline;">' . esc_html( $label ) . '</h3> <span class="post-meta-date">' . count( $posts ) . ' update' . ( 1 === count( $posts ) ? '' : 's' ) . '</span></summary><ul class="ipob-tl-list" style="list-style:none; padding:0; margin:0;">' . $items . '</ul></details>';
			}
			$n++;
		}
		$milestones = $get( 'milestones' );
		if ( is_array( $milestones ) && $milestones ) : ?>
			<section class="ipob-tl-milestones" id="timeline-milestones" style="margin:0 0 16px;">
				<h3 class="ipob-tl-date">Milestones</h3>
				<ul style="list-style:none; padding:0; margin:0; font-size:14px;">
					<?php foreach ( $milestones as $ms ) :
						$d = is_array( $ms ) ? ( $ms['date'] ?? '' ) : '';
						$l = is_array( $ms ) ? ( $ms['label'] ?? '' ) : '';
						$u = is_array( $ms ) ? ( $ms['url'] ?? '' ) : '';
						if ( '' === $l ) { continue; } ?>
						<li style="padding:6px 0; border-bottom:1px solid var(--border-light);">
							<time class="post-meta-date" datetime="<?php echo esc_attr( $d ); ?>"><?php echo esc_html( ipob_short_date( $d ) ); ?></time> &middot;
							<?php if ( $u ) : ?><a href="<?php echo esc_url( $u ); ?>"><?php echo esc_html( $l ); ?></a><?php else : ?><strong><?php echo esc_html( $l ); ?></strong><?php endif; ?>
						</li>
					<?php endforeach; ?>
				</ul>
			</section>
		<?php endif; ?>

		<nav class="ipob-tl-jump" aria-label="Jump to a date" style="margin-bottom:14px;">
			<strong style="font-size:13px;">Jump to date:</strong>
			<ul style="display:flex; flex-wrap:wrap; gap:10px; list-style:none; margin:6px 0 0; padding:0; font-size:13px;"><?php echo wp_kses_post( $jump ); ?></ul>
		</nav>
		<?php echo $blocks; ?>

		<?php if ( $total > $per_page ) : ?>
			<nav class="pagination-wrapper" style="margin-top:18px;"><?php echo wp_kses_post( paginate_links( array( 'total' => (int) ceil( $total / $per_page ), 'current' => $paged, 'prev_text' => '&larr; Older', 'next_text' => 'Newer &rarr;' ) ) ); ?></nav>
		<?php endif; ?>
	<?php endif; wp_reset_postdata(); ?>

	<!-- N36-2 Item 9: Tidy footer note block with divider -->
	<div class="ipob-hub-footer-notes" style="margin-top:28px; padding-top:16px; border-top:1px solid var(--border-light); font-size:12px; color:var(--text-muted); line-height:1.6;">
		<p style="margin:0 0 6px;">
			Find <a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>" style="text-decoration:underline;">allotment status</a>,
			<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" style="text-decoration:underline;">GMP updates</a> and
			<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>" style="text-decoration:underline;">listed IPOs</a>.
		</p>
		<p style="margin:0 0 6px;">Updates to this page are written and published automatically by IPO Bulletin.</p>
		<p style="margin:0;">Information, not investment advice. IPO Bulletin is not registered with SEBI as an Investment Adviser or Research Analyst. The GMP is unofficial; it is not a forecast of the listing price.</p>
	</div>

	<?php if ( 'term' === $hub_type ) { comments_template(); } ?>
</main>
<?php
$schema = array_filter( array(
	'@context'    => 'https://schema.org',
	'@type'       => 'Event',
	'name'        => $h1,
	'url'         => ( 'term' === $hub_type && $hub_id ) ? get_term_link( $hub_id, 'ipob_ipo' ) : get_permalink( $hub_id ),
	'description' => 'Dates, price band, lot size, unofficial GMP, subscription and allotment updates for ' . $term_name . '.',
	'startDate'   => $open_date ?: null,
	'endDate'     => $close_date ?: null,
	'eventStatus' => 'https://schema.org/EventScheduled',
) );

// N27 §4: Organization linked to Event
if ( ! empty( $company_profile ) && is_array( $company_profile ) ) {
	$loc = $company_profile['location'] ?? array();
	$schema['organizer'] = array_filter( array(
		'@type'        => 'Organization',
		'name'         => $company_profile['company_name'] ?? $term_name,
		'url'          => ! empty( $company_profile['official_url'] ) ? $company_profile['official_url'] : null,
		'address'      => ( ! empty( $loc['hq_city'] ) || ! empty( $loc['hq_state'] ) ) ? array_filter( array(
			'@type'           => 'PostalAddress',
			'addressLocality' => $loc['hq_city'] ?? null,
			'addressRegion'   => $loc['hq_state'] ?? null,
			'addressCountry'  => 'IN',
		) ) : null,
		'foundingDate' => ! empty( $loc['founded_year'] ) ? (string) $loc['founded_year'] : null,
	) );
}
// N28 §11: DigitalDocument subjectOf links in JSON-LD
if ( ! empty( $valid_docs ) && is_array( $valid_docs ) ) {
	$schema['subjectOf'] = array();
	foreach ( $valid_docs as $vd ) {
		$schema['subjectOf'][] = array_filter( array(
			'@type'      => 'DigitalDocument',
			'name'       => $vd['name'] ?? 'Official Offer Document',
			'url'        => $vd['url'] ?? '',
			'fileFormat' => 'application/pdf',
		) );
	}
}
echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
get_footer();
