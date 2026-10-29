with open('wp-theme/ipobulletin-v4-409/style.css', 'r', encoding='utf-8') as f:
    css = f.read()

# 1. Bump version to 4.1.18
css = css.replace('Version: 4.1.17', 'Version: 4.1.18')

# 2. Add glossary term and chip styles
glossary_css_addition = """
/* N33: Glossary terms and hover triggers */
.ipob-term,
a.ipob-term {
  text-decoration: underline dotted #0d9488;
  text-underline-offset: 3px;
  cursor: help;
  transition: color 0.15s ease, text-decoration-color 0.15s ease;
}
.ipob-term:hover,
.ipob-term:focus,
a.ipob-term:hover,
a.ipob-term:focus {
  color: var(--brand-accent, #0d9488);
  text-decoration: underline solid #0d9488;
}
.ipob-hub-glossary-chips {
  margin: 12px 0;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.ipob-glossary-chip {
  display: inline-block;
  padding: 4px 12px;
  background: var(--accent-soft, rgba(13, 148, 136, 0.12));
  color: var(--brand-accent, #0d9488);
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
  text-decoration: none;
  transition: background 0.15s ease, color 0.15s ease;
}
.ipob-glossary-chip:hover {
  background: var(--brand-accent, #0d9488);
  color: #ffffff;
}
"""
if '.ipob-term' not in css:
    css += glossary_css_addition

with open('wp-theme/ipobulletin-v4-409/style.css', 'w', encoding='utf-8') as f:
    f.write(css)

print('Updated style.css successfully')

# Now taxonomy-ipob_ipo.php
with open('wp-theme/ipobulletin-v4-409/taxonomy-ipob_ipo.php', 'r', encoding='utf-8') as f:
    php = f.read()

# 1. Subscription text fallback
old_sub = """$subscription_text = ( null !== $subscription && '' !== $subscription )
	? ( function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $subscription ) : ( $subscription . 'x' ) )
	: 'Bidding data appears after day 1';"""

new_sub = """$sub_val = function_exists( 'ipob_format_subscription' ) ? ipob_format_subscription( $subscription ) : '';
if ( '—' === $sub_val || '' === $sub_val || null === $subscription || '' === $subscription || ( is_numeric( $subscription ) && (float) $subscription <= 0 ) ) {
	$subscription_text = 'Bidding data appears after day 1';
} else {
	$subscription_text = $sub_val;
}"""

if old_sub in php:
    php = php.replace(old_sub, new_sub)
else:
    print('WARNING: old_sub not matched')

# 2. Subscription box rendering - no bare dash
old_sub_box = """<div class="hero-card" id="subscription" style="padding:16px;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Subscription</h2>
			<div style="font-size:22px; font-weight:700;"><?php echo esc_html( $subscription_text ); ?></div>
			<p style="font-size:12px; margin:8px 0 0;">Based on final bid counts published by the exchange after the issue closes.</p>
		</div>"""

new_sub_box = """<div class="hero-card" id="subscription" style="padding:16px;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Subscription</h2>
			<div style="font-size:<?php echo ( 'Bidding data appears after day 1' === $subscription_text ) ? '15px; font-weight:600; color:var(--text-muted);' : '22px; font-weight:700;'; ?>"><?php echo esc_html( $subscription_text ); ?></div>
			<p style="font-size:12px; margin:8px 0 0;">Based on final bid counts published by the exchange after the issue closes.</p>
		</div>"""

if old_sub_box in php:
    php = php.replace(old_sub_box, new_sub_box)
else:
    print('WARNING: old_sub_box not matched')

# 3. Documents block merge from n28/hub_documents.json and bridge row
old_doc_block = """	<!-- 9. DOCUMENTS (N28 §11) -->
	<?php
	if ( is_string( $documents ) && '' !== trim( $documents ) ) {
		$dec = json_decode( $documents, true );
		if ( is_array( $dec ) ) {
			$documents = $dec;
		}
	}
	?>
	<?php if ( is_array( $documents ) && $documents ) : ?>
	<?php
	$valid_docs = array();
	foreach ( $documents as $k => $item ) {
		if ( is_array( $item ) ) {
			$u = $item['url'] ?? '';
			if ( is_string( $u ) && preg_match( '#^https?://#i', $u ) ) {
				$valid_docs[] = $item;
			}
		} elseif ( is_string( $item ) && preg_match( '#^https?://#i', $item ) ) {
			$valid_docs[] = array(
				'name'      => is_string( $k ) ? $k : 'Official Document',
				'url'       => $item,
				'source'    => 'SEBI',
				'file_type' => 'PDF',
			);
		}
	}
	?>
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
	<?php endif; ?>"""

new_doc_block = """	<!-- 9. DOCUMENTS (N28 §11 / N33 §2) -->
	<?php
	$doc_list = array();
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
							<a href="<?php echo esc_url( $d_url ); ?>" class="btn-auth-header" target="_blank" rel="noopener" style="display:inline-block; padding:6px 14px; font-size:13px; text-decoration:none; background:var(--brand-accent); color:#ffffff; border-radius:6px; font-weight:600;">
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
	<?php endif; ?>"""

if old_doc_block in php:
    php = php.replace(old_doc_block, new_doc_block)
else:
    print('WARNING: old_doc_block not matched')

# 4. Terms strip: real links for candidate terms (lot size, price band, GMP, ASBA, allotment, SME IPO, market maker)
old_terms_strip = """	<?php
	// "Terms used on this page" — glossary chips linking glossary pages
	if ( function_exists( 'ipob_hub_glossary_chips' ) ) :
		$terms = array(
			'price band' => 'Price Band of an IPO',
			'lot size' => 'Lot Size in IPOs',
			'issue size' => 'Issue Size of an IPO',
			'GMP' => 'Grey Market Premium',
			'ASBA' => 'Application Supported by Blocked Amount',
			'UPI' => 'Unified Payments Interface',
			'RHP' => 'Red Herring Prospectus',
			'DRHP' => 'Draft Red Herring Prospectus',
			'face value' => 'Face Value of a Share',
			'allotment' => 'IPO Allotment Process',
			'bidding' => 'IPO Bidding Process',
			'SME IPO' => 'SME Initial Public Offering',
			'market maker' => 'Market Maker in IPOs',
		);
		$terms_html = ipob_hub_glossary_chips( $term_name . ' ' . ( is_string( $brief ) ? $brief : '' ), $terms );
		if ( $terms_html ) : ?>
		<div class="hero-card" id="terms" style="margin-bottom:24px; padding:12px 16px;">
			<div style="font-size:13px; color:var(--muted-foreground); margin-bottom:6px;">Terms used on this page:</div>
			<?php echo $terms_html; ?>
		</div>
		<?php endif; ?>
	<?php endif; ?>"""

new_terms_strip = """	<?php
	// "Terms used on this page" (N33 §1) — candidate terms: lot size, price band, GMP, ASBA, allotment, SME IPO, market maker.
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
	$known_terms = function_exists( 'ipob_glossary_terms' ) ? ipob_glossary_terms() : array();
	foreach ( $candidate_slugs as $c_slug => $c_label ) {
		$term_url = '';
		if ( isset( $known_terms[ $c_slug ] ) && ! empty( $known_terms[ $c_slug ]['url'] ) ) {
			$term_url = $known_terms[ $c_slug ]['url'];
		} elseif ( function_exists( 'get_page_by_path' ) && get_page_by_path( $c_slug, OBJECT, 'ipob_term' ) ) {
			$term_url = function_exists( 'home_url' ) ? home_url( '/glossary/' . $c_slug . '/' ) : ( '/glossary/' . $c_slug . '/' );
		}
		if ( '' !== $term_url ) {
			$valid_term_chips[] = array(
				'slug'  => $c_slug,
				'label' => $c_label,
				'url'   => $term_url,
			);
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
	<?php endif; ?>"""

if old_terms_strip in php:
    php = php.replace(old_terms_strip, new_terms_strip)
else:
    print('WARNING: old_terms_strip not matched')

# 5. Remove the stray "SI" chip above the Lot calculator (lines 744-759)
old_logo_block = """	<!-- Logo / initials -->
	<?php
	$logo_url   = (string) $meta( 'logo_url', '' );
	$logo_source= (string) $meta( 'logo_source', '' );
	$initials   = strtoupper( mb_substr( preg_replace( '/[^A-Za-z ]/', '', $term_name ), 0, 1 ) . mb_substr( strrchr( trim( $term_name ), ' ' ) ?: '', 1, 1 ) );
	?>
	<?php if ( $logo_url || $initials ) : ?>
	<div class="ipob-hub-logo" style="display:flex; align-items:center; gap:10px; margin:0 0 14px;">
		<?php if ( $logo_url ) : ?>
			<img src="<?php echo esc_url( $logo_url ); ?>" alt="<?php echo esc_attr( $term_name . ' logo' ); ?>" width="48" height="48" loading="lazy" style="border-radius:8px; object-fit:contain; background:#fff;">
		<?php else : ?>
			<span class="ipob-initials" aria-hidden="true" style="width:48px; height:48px; border-radius:8px; display:inline-flex; align-items:center; justify-content:center; font-weight:800; background:rgba(59,130,246,.15); color:#3b82f6;"><?php echo esc_html( $initials ); ?></span>
		<?php endif; ?>
		<?php if ( $logo_source ) : ?><span class="post-meta-date">Logo: company source</span><?php endif; ?>
	</div>
	<?php endif; ?>"""

if old_logo_block in php:
    php = php.replace(old_logo_block, '	<!-- Stray initials/logo block removed per N33 §3 -->')
else:
    print('WARNING: old_logo_block not matched')

# 6. Autolink brief if ipob_glossary_autolink is available
old_brief = "<?php echo wp_kses_post( wpautop( $brief ) ); ?>"
new_brief = "<?php echo function_exists( 'ipob_glossary_autolink' ) ? ipob_glossary_autolink( wp_kses_post( wpautop( $brief ) ) ) : wp_kses_post( wpautop( $brief ) ); ?>"
if old_brief in php:
    php = php.replace(old_brief, new_brief)
else:
    print('WARNING: old_brief not matched')

with open('wp-theme/ipobulletin-v4-409/taxonomy-ipob_ipo.php', 'w', encoding='utf-8') as f:
    f.write(php)

print('Updated taxonomy-ipob_ipo.php successfully')
