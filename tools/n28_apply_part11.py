"""Apply Part 11 updates to taxonomy-ipob_ipo.php and ipob-hubs.php."""
import re

def update_taxonomy_template():
    path = "wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    c_norm = c.replace("\r\n", "\n")

    old_sec = """\t<!-- 9. DOCUMENTS -->
\t<?php if ( is_array( $documents ) && $documents ) : ?>
\t<section class="hero-card" id="documents" style="margin-bottom:24px; padding:16px;">
\t\t<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Documents</h2>
\t\t<ul style="margin:0; padding-left:18px; font-size:14px; line-height:1.8;">
\t\t\t<?php foreach ( $documents as $label => $url ) : ?>
\t\t\t\t<?php if ( ! is_string( $url ) || ! preg_match( '#^https?://#i', $url ) ) { continue; } ?>
\t\t\t\t<li><a href="<?php echo esc_url( $url ); ?>" rel="nofollow noopener" target="_blank"><?php echo esc_html( is_string( $label ) ? $label : 'Official document' ); ?></a> <span class="post-meta-date">(official source)</span></li>
\t\t\t<?php endforeach; ?>
\t\t</ul>
\t\t<p class="post-meta-date" style="margin:8px 0 0;">Official documents are linked at their source, never copied.</p>
\t</section>
\t<?php endif; ?>"""

    new_sec = """\t<!-- 9. OFFICIAL DOCUMENTS (N28 §11) -->
\t<?php
\t$valid_docs = array();
\tif ( is_string( $documents ) && '' !== trim( $documents ) ) {
\t\t$dec = json_decode( $documents, true );
\t\tif ( is_array( $dec ) ) {
\t\t\t$documents = $dec;
\t\t}
\t}
\tif ( is_array( $documents ) && ! empty( $documents ) ) {
\t\tforeach ( $documents as $k => $item ) {
\t\t\tif ( is_array( $item ) ) {
\t\t\t\t$u = $item['url'] ?? '';
\t\t\t\tif ( is_string( $u ) && preg_match( '#^https?://#i', $u ) ) {
\t\t\t\t\t$valid_docs[] = $item;
\t\t\t\t}
\t\t\t} elseif ( is_string( $item ) && preg_match( '#^https?://#i', $item ) ) {
\t\t\t\t$valid_docs[] = array(
\t\t\t\t\t'name'      => is_string( $k ) ? $k : 'Official Document',
\t\t\t\t\t'url'       => $item,
\t\t\t\t\t'source'    => 'SEBI',
\t\t\t\t\t'file_type' => 'PDF',
\t\t\t\t);
\t\t\t}
\t\t}
\t}
\t?>
\t<?php if ( ! empty( $valid_docs ) ) : ?>
\t<section class="hero-card" id="documents" style="margin-bottom:24px; padding:20px;">
\t\t<div style="display:flex; align-items:baseline; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:14px;">
\t\t\t<h2 style="font-size:17px; font-weight:700; margin:0;">📄 Official Filings &amp; Regulatory Documents</h2>
\t\t\t<span class="post-meta-date" style="font-size:12px;">Direct links to regulatory repositories (SEBI, NSE, BSE, Registrars)</span>
\t\t</div>
\t\t<div class="ipob-table-wrapper" style="overflow-x:auto;">
\t\t\t<table class="ipob-table" style="width:100%; border-collapse:collapse; font-size:14px;">
\t\t\t\t<thead>
\t\t\t\t\t<tr style="text-align:left; border-bottom:1px solid var(--border-color);">
\t\t\t\t\t\t<th style="padding:10px 12px;">Document Name</th>
\t\t\t\t\t\t<th style="padding:10px 12px;">Filed Date</th>
\t\t\t\t\t\t<th style="padding:10px 12px;">Type &amp; Size</th>
\t\t\t\t\t\t<th style="padding:10px 12px;">Source</th>
\t\t\t\t\t\t<th style="padding:10px 12px; text-align:right;">Action</th>
\t\t\t\t\t</tr>
\t\t\t\t</thead>
\t\t\t\t<tbody>
\t\t\t\t\t<?php foreach ( $valid_docs as $doc ) : ?>
\t\t\t\t\t<?php
\t\t\t\t\t$d_name   = $doc['name'] ?? 'Offer Document';
\t\t\t\t\t$d_url    = $doc['url'] ?? '';
\t\t\t\t\t$d_date   = ! empty( $doc['filed_date'] ) ? $doc['filed_date'] : '—';
\t\t\t\t\t$d_type   = $doc['file_type'] ?? 'PDF';
\t\t\t\t\t$d_size   = ! empty( $doc['file_size'] ) ? ( ' • ' . $doc['file_size'] ) : '';
\t\t\t\t\t$d_type_size = $d_type . $d_size;
\t\t\t\t\t$d_source = ! empty( $doc['source'] ) ? $doc['source'] : 'SEBI';
\t\t\t\t\t$source_cls = strtolower( preg_replace( '/[^a-z0-9]+/', '-', $d_source ) );
\t\t\t\t\t?>
\t\t\t\t\t<tr style="border-top:1px solid var(--border-light);">
\t\t\t\t\t\t<td style="padding:12px;"><strong><?php echo esc_html( $d_name ); ?></strong></td>
\t\t\t\t\t\t<td style="padding:12px;" class="tnum"><?php echo esc_html( $d_date ); ?></td>
\t\t\t\t\t\t<td style="padding:12px;" class="tnum"><?php echo esc_html( $d_type_size ); ?></td>
\t\t\t\t\t\t<td style="padding:12px;">
\t\t\t\t\t\t\t<span class="badge-board <?php echo esc_attr( $source_cls ); ?>"><?php echo esc_html( $d_source ); ?></span>
\t\t\t\t\t\t</td>
\t\t\t\t\t\t<td style="padding:12px; text-align:right;">
\t\t\t\t\t\t\t<a href="<?php echo esc_url( $d_url ); ?>" class="btn-auth-header" target="_blank" rel="noopener nofollow" style="display:inline-block; padding:6px 14px; font-size:13px; text-decoration:none; background:var(--brand-accent); color:#ffffff; border-radius:6px; font-weight:600;">
\t\t\t\t\t\t\t\tDownload PDF ↗
\t\t\t\t\t\t\t</a>
\t\t\t\t\t\t</td>
\t\t\t\t\t</tr>
\t\t\t\t\t<?php endforeach; ?>
\t\t\t\t</tbody>
\t\t\t\t</table>
\t\t</div>
\t\t<p class="post-meta-date" style="margin:12px 0 0; font-size:12px; line-height:1.4;">
\t\t\tLinks point directly to the original regulatory repository. Official documents are never hosted or modified on our servers.
\t\t</p>
\t</section>
\t<?php endif; ?>"""

    assert old_sec in c_norm, "old_sec not found in taxonomy-ipob_ipo.php"
    c_norm = c_norm.replace(old_sec, new_sec, 1)

    # Add JSON-LD subjectOf
    old_jsonld = """echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';"""
    new_jsonld = """// N28 §11: DigitalDocument subjectOf links in JSON-LD
if ( ! empty( $valid_docs ) && is_array( $valid_docs ) ) {
\t$schema['subjectOf'] = array();
\tforeach ( $valid_docs as $vd ) {
\t\t$schema['subjectOf'][] = array_filter( array(
\t\t\t'@type'      => 'DigitalDocument',
\t\t\t'name'       => $vd['name'] ?? 'Official Offer Document',
\t\t\t'url'        => $vd['url'] ?? '',
\t\t\t'fileFormat' => 'application/pdf',
\t\t) );
\t}
}
echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';"""

    assert old_jsonld in c_norm, "old_jsonld not found in taxonomy-ipob_ipo.php"
    c_norm = c_norm.replace(old_jsonld, new_jsonld, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("taxonomy-ipob_ipo.php updated for Part 11")

def update_ipob_hubs():
    path = "wp-plugin/ipob-hubs/ipob-hubs.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    c = c.replace("Version:            1.3.16", "Version:            1.3.17")
    c = c.replace("define( 'IPOB_HUBS_VERSION', '1.3.15' );", "define( 'IPOB_HUBS_VERSION', '1.3.17' );")
    with open(path, "w", encoding="utf-8") as f:
        f.write(c)
    print("ipob-hubs.php bumped to 1.3.17")

if __name__ == "__main__":
    update_taxonomy_template()
    update_ipob_hubs()
