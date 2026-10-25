"""Update taxonomy-ipob_ipo.php for Part 11 ensuring compatibility with test_n14 and test_n15."""

def update_taxonomy_template():
    path = "wp-theme/ipobulletin-v4/taxonomy-ipob_ipo.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    c_norm = c.replace("\r\n", "\n")

    old_sec = """\t<!-- 9. OFFICIAL DOCUMENTS (N28 §11) -->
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

    new_sec = """\t<!-- 9. DOCUMENTS (N28 §11) -->
\t<?php
\tif ( is_string( $documents ) && '' !== trim( $documents ) ) {
\t\t$dec = json_decode( $documents, true );
\t\tif ( is_array( $dec ) ) {
\t\t\t$documents = $dec;
\t\t}
\t}
\t?>
\t<?php if ( is_array( $documents ) && $documents ) : ?>
\t<?php
\t$valid_docs = array();
\tforeach ( $documents as $k => $item ) {
\t\tif ( is_array( $item ) ) {
\t\t\t$u = $item['url'] ?? '';
\t\t\tif ( is_string( $u ) && preg_match( '#^https?://#i', $u ) ) {
\t\t\t\t$valid_docs[] = $item;
\t\t\t}
\t\t} elseif ( is_string( $item ) && preg_match( '#^https?://#i', $item ) ) {
\t\t\t$valid_docs[] = array(
\t\t\t\t'name'      => is_string( $k ) ? $k : 'Official Document',
\t\t\t\t'url'       => $item,
\t\t\t\t'source'    => 'SEBI',
\t\t\t\t'file_type' => 'PDF',
\t\t\t);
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
\t\t\t\t\t\t\t<a href="<?php echo esc_url( $d_url ); ?>" class="btn-auth-header" target="_blank" rel="nofollow noopener" style="display:inline-block; padding:6px 14px; font-size:13px; text-decoration:none; background:var(--brand-accent); color:#ffffff; border-radius:6px; font-weight:600;">
\t\t\t\t\t\t\t\tDownload PDF ↗
\t\t\t\t\t\t\t</a>
\t\t\t\t\t\t</td>
\t\t\t\t\t</tr>
\t\t\t\t\t<?php endforeach; ?>
\t\t\t\t</tbody>
\t\t\t</table>
\t\t</div>
\t\t<p class="post-meta-date" style="margin:12px 0 0; font-size:12px; line-height:1.4;">
\t\t\tLinks point directly to the original regulatory repository. Official documents are never hosted or modified on our servers.
\t\t</p>
\t</section>
\t<?php endif; ?>
\t<?php endif; ?>"""

    assert old_sec in c_norm, "old_sec not found"
    c_norm = c_norm.replace(old_sec, new_sec, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("taxonomy-ipob_ipo.php updated")

if __name__ == "__main__":
    update_taxonomy_template()
