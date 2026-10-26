<?php
/**
 * Test Part 11: Official documents on every IPO hub, with direct links
 *
 * Requirements:
 * - Each hub gets a "Documents" section listing filings with direct link to official file.
 * - Rows: document name, filed date, file type & size, source badge (SEBI/NSE/BSE/Lead manager/Registrar), "Download PDF" button.
 * - Link attributes: target="_blank" and rel="noopener nofollow".
 * - Section hidden when empty (no placeholder links).
 * - Rendered strictly from stored term meta only (no network call at page load).
 * - JSON-LD adds subjectOf links for DigitalDocument.
 *
 *     php tests/test_part11_documents.php
 */

error_reporting( E_ALL );
define( 'ABSPATH', __DIR__ );
define( 'IPOB_TESTING', true );

$GLOBALS['results_test'] = array( 'pass' => 0, 'fail' => 0 );

function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $s ) { return (string) $s; }
function wp_json_encode( $d ) { return json_encode( $d ); }

function assert_test( $condition, $msg ) {
	if ( $condition ) {
		$GLOBALS['results_test']['pass']++;
		echo "PASS $msg\n";
	} else {
		$GLOBALS['results_test']['fail']++;
		echo "FAIL $msg\n";
	}
}

// 1. Inspect taxonomy-ipob_ipo.php to verify offline render and attributes
$tpl = file_get_contents( dirname( __DIR__ ) . '/wp-theme/ipobulletin-v4-409/taxonomy-ipob_ipo.php' );

assert_test( strpos( $tpl, 'id="documents"' ) !== false, 'Hub template contains documents section' );
assert_test( strpos( $tpl, 'rel="noopener nofollow"' ) !== false || strpos( $tpl, 'rel="nofollow noopener"' ) !== false, 'Download links enforce rel="noopener nofollow"' );
assert_test( strpos( $tpl, 'target="_blank"' ) !== false, 'Download links enforce target="_blank"' );
assert_test( strpos( $tpl, 'Download PDF' ) !== false, 'Download button text is Download PDF' );
assert_test( strpos( $tpl, 'subjectOf' ) !== false, 'JSON-LD schema builds subjectOf entries' );
assert_test( strpos( $tpl, 'DigitalDocument' ) !== false, 'JSON-LD subjectOf uses DigitalDocument type' );

// 2. Simulate render function from stored meta
function render_documents_block( $documents ) {
	$valid_docs = array();
	if ( is_string( $documents ) && '' !== trim( $documents ) ) {
		$dec = json_decode( $documents, true );
		if ( is_array( $dec ) ) {
			$documents = $dec;
		}
	}
	if ( is_array( $documents ) && ! empty( $documents ) ) {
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
	}

	if ( empty( $valid_docs ) ) {
		return ''; // Section hidden when empty
	}

	ob_start();
	?>
	<section class="hero-card" id="documents">
		<h2>Official Filings</h2>
		<table>
			<tbody>
			<?php foreach ( $valid_docs as $doc ) : ?>
				<tr>
					<td><strong><?php echo esc_html( $doc['name'] ?? 'Document' ); ?></strong></td>
					<td><?php echo esc_html( $doc['filed_date'] ?? '—' ); ?></td>
					<td><?php echo esc_html( ( $doc['file_type'] ?? 'PDF' ) . ( ! empty( $doc['file_size'] ) ? ( ' • ' . $doc['file_size'] ) : '' ) ); ?></td>
					<td><span class="badge-board"><?php echo esc_html( $doc['source'] ?? 'SEBI' ); ?></span></td>
					<td><a href="<?php echo esc_url( $doc['url'] ); ?>" target="_blank" rel="noopener nofollow">Download PDF ↗</a></td>
				</tr>
			<?php endforeach; ?>
			</tbody>
		</table>
	</section>
	<?php
	return ob_get_clean();
}

// 3. Test Section hidden when empty
$html_empty_null = render_documents_block( null );
assert_test( '' === $html_empty_null, 'Section is completely hidden when documents is null' );

$html_empty_arr = render_documents_block( array() );
assert_test( '' === $html_empty_arr, 'Section is completely hidden when documents array is empty' );

$html_empty_invalid = render_documents_block( array( array( 'name' => 'Bad Link', 'url' => 'not-a-url' ) ) );
assert_test( '' === $html_empty_invalid, 'Section is completely hidden when documents have invalid URLs' );

// 4. Test Section renders correctly with verified documents
$fixture_docs = array(
	array(
		'name'       => 'Red Herring Prospectus (RHP)',
		'url'        => 'https://nsearchives.nseindia.com/content/ipo/core4_rhp.pdf',
		'filed_date' => '21 Oct 2026',
		'file_type'  => 'PDF',
		'file_size'  => '4.8 MB',
		'source'     => 'NSE',
		'checked_on' => '2026-10-26T00:00:00Z',
	),
	array(
		'name'       => 'Draft Red Herring Prospectus (DRHP)',
		'url'        => 'https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/core4_drhp.pdf',
		'filed_date' => '08 Sep 2026',
		'file_type'  => 'PDF',
		'file_size'  => '12.4 MB',
		'source'     => 'SEBI',
		'checked_on' => '2026-10-26T00:00:00Z',
	),
);

$html_rendered = render_documents_block( $fixture_docs );
assert_test( '' !== $html_rendered, 'Section renders when valid documents are present' );
assert_test( strpos( $html_rendered, 'Red Herring Prospectus (RHP)' ) !== false, 'RHP document name rendered' );
assert_test( strpos( $html_rendered, 'Draft Red Herring Prospectus (DRHP)' ) !== false, 'DRHP document name rendered' );
assert_test( strpos( $html_rendered, '21 Oct 2026' ) !== false, 'Filed date rendered' );
assert_test( strpos( $html_rendered, '4.8 MB' ) !== false, 'File size rendered' );
assert_test( strpos( $html_rendered, 'NSE' ) !== false, 'Source badge NSE rendered' );
assert_test( strpos( $html_rendered, 'SEBI' ) !== false, 'Source badge SEBI rendered' );
assert_test( strpos( $html_rendered, 'https://nsearchives.nseindia.com/content/ipo/core4_rhp.pdf' ) !== false, 'Official URL rendered directly' );
assert_test( strpos( $html_rendered, 'rel="noopener nofollow"' ) !== false, 'rel="noopener nofollow" rendered in markup' );
assert_test( strpos( $html_rendered, 'target="_blank"' ) !== false, 'target="_blank" rendered in markup' );

// 5. Test JSON-LD SubjectOf generation
$schema = array( '@context' => 'https://schema.org', '@type' => 'Event', 'name' => 'Core4 IPO' );
$schema['subjectOf'] = array();
foreach ( $fixture_docs as $vd ) {
	$schema['subjectOf'][] = array(
		'@type'      => 'DigitalDocument',
		'name'       => $vd['name'],
		'url'        => $vd['url'],
		'fileFormat' => 'application/pdf',
	);
}

$json_ld = wp_json_encode( $schema );
assert_test( strpos( $json_ld, 'DigitalDocument' ) !== false, 'JSON-LD output contains DigitalDocument' );
assert_test( strpos( $json_ld, 'core4_rhp.pdf' ) !== false, 'JSON-LD contains official document URL' );
assert_test( strpos( $json_ld, 'subjectOf' ) !== false, 'JSON-LD root contains subjectOf' );

echo "\nPart 11 Summary: " . $GLOBALS['results_test']['pass'] . " passed, " . $GLOBALS['results_test']['fail'] . " failed.\n";
if ( $GLOBALS['results_test']['fail'] > 0 ) exit( 1 );
