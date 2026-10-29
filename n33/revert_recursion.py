with open('wp-plugin/ipob-glossary/ipob-glossary.php', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace the recursive process_node with the original text node iteration, but with:
# 1. $linked_slugs tracking for clean footer output
# 2. $current_slug exclusion on term's own page
# 3. expanded needles (GMP, ASBA, etc.)
# 4. skip_tags with button
# 5. maxlinks = 10

old_block = """\t$linked_slugs = array();
\t$process_node = function( $node ) use ( &$process_node, $doc, &$needles, &$terms, &$used, &$linked_slugs, &$link_count ) {
\t\tif ( $link_count >= IPOB_GLOSSARY_MAXLINKS || ! $node || ! $node->parentNode ) {
\t\t\treturn;
\t\t}
\t\t$text = $node->nodeValue;
\t\tif ( '' === trim( $text ) ) {
\t\t\treturn;
\t\t}
\t\tforeach ( $needles as $needle => $slug ) {
\t\t\tif ( $link_count >= IPOB_GLOSSARY_MAXLINKS || '' === $needle || isset( $used[ $slug ] ) ) {
\t\t\t\tcontinue;
\t\t\t}
\t\t\t// Whole-word match (case-insensitive).
\t\t\t$pattern = '/(?<![\\\\w>])(' . preg_quote( $needle, '/' ) . ')(?![\\\\w<])/i';
\t\t\t$matches = array();
\t\t\tif ( ! preg_match( $pattern, $text, $matches, PREG_OFFSET_CAPTURE ) ) {
\t\t\t\tcontinue;
\t\t\t}
\t\t\t$t = $terms[ $slug ];

\t\t\t// Split the text node around the match.
\t\t\t$match = $matches[1];
\t\t\t$before = substr( $text, 0, $match[1] );
\t\t\t$matched_text = $match[0];
\t\t\t$after = substr( $text, $match[1] + strlen( $matched_text ) );

\t\t\t$frag = $doc->createDocumentFragment();
\t\t\tif ( '' !== $before ) {
\t\t\t\t$frag->appendChild( $doc->createTextNode( $before ) );
\t\t\t}
\t\t\t$link = $doc->createElement( 'a' );
\t\t\t$link->setAttribute( 'class', 'ipob-term' );
\t\t\t$link->setAttribute( 'href', esc_url_raw( $t['url'] ) );
\t\t\t$link->setAttribute( 'data-term', esc_attr( $slug ) );
\t\t\t$link->setAttribute( 'data-kind', esc_attr( $t['kind'] ) );
\t\t\t$link->appendChild( $doc->createTextNode( $matched_text ) );
\t\t\t$frag->appendChild( $link );

\t\t\t$after_node = null;
\t\t\tif ( '' !== $after ) {
\t\t\t\t$after_node = $doc->createTextNode( $after );
\t\t\t\t$frag->appendChild( $after_node );
\t\t\t}

\t\t\t$node->parentNode->replaceChild( $frag, $node );

\t\t\t$used[ $slug ] = true;
\t\t\t$linked_slugs[ $slug ] = true;
\t\t\t$link_count++;

\t\t\tif ( null !== $after_node && $link_count < IPOB_GLOSSARY_MAXLINKS ) {
\t\t\t\t$process_node( $after_node );
\t\t\t}
\t\t\tbreak;
\t\t}
\t};

\tforeach ( $text_nodes as $node ) {
\t\tif ( $link_count >= IPOB_GLOSSARY_MAXLINKS ) {
\t\t\tbreak;
\t\t}
\t\t$process_node( $node );
\t}"""

new_block = """\t$linked_slugs = array();
\tforeach ( $text_nodes as $node ) {
\t\tif ( $link_count >= IPOB_GLOSSARY_MAXLINKS ) {
\t\t\tbreak;
\t\t}
\t\t$text = $node->nodeValue;
\t\tif ( '' === trim( $text ) ) {
\t\t\tcontinue;
\t\t}
\t\tforeach ( $needles as $needle => $slug ) {
\t\t\tif ( $link_count >= IPOB_GLOSSARY_MAXLINKS || '' === $needle || isset( $used[ $slug ] ) ) {
\t\t\t\tcontinue;
\t\t\t}
\t\t\t// Whole-word match (case-insensitive).
\t\t\t$pattern = '/(?<![\\\\w>])(' . preg_quote( $needle, '/' ) . ')(?![\\\\w<])/i';
\t\t\t$matches = array();
\t\t\tif ( ! preg_match( $pattern, $text, $matches, PREG_OFFSET_CAPTURE ) ) {
\t\t\t\tcontinue;
\t\t\t}
\t\t\t$t = $terms[ $slug ];

\t\t\t// Split the text node around the match.
\t\t\t$match = $matches[1];
\t\t\t$before = substr( $text, 0, $match[1] );
\t\t\t$matched_text = $match[0];
\t\t\t$after = substr( $text, $match[1] + strlen( $matched_text ) );

\t\t\t$frag = $doc->createDocumentFragment();
\t\t\tif ( '' !== $before ) {
\t\t\t\t$frag->appendChild( $doc->createTextNode( $before ) );
\t\t\t}
\t\t\t$link = $doc->createElement( 'a' );
\t\t\t$link->setAttribute( 'class', 'ipob-term' );
\t\t\t$link->setAttribute( 'href', esc_url_raw( $t['url'] ) );
\t\t\t$link->setAttribute( 'data-term', esc_attr( $slug ) );
\t\t\t$link->setAttribute( 'data-kind', esc_attr( $t['kind'] ) );
\t\t\t$link->appendChild( $doc->createTextNode( $matched_text ) );
\t\t\t$frag->appendChild( $link );
\t\t\tif ( '' !== $after ) {
\t\t\t\t$frag->appendChild( $doc->createTextNode( $after ) );
\t\t\t}

\t\t\t$node->parentNode->replaceChild( $frag, $node );

\t\t\t$used[ $slug ] = true;
\t\t\t$linked_slugs[ $slug ] = true;
\t\t\t$link_count++;
\t\t\tbreak; // only one link per text node (first-mention only)
\t\t}
\t}"""

if old_block in c:
    c = c.replace(old_block, new_block)
    with open('wp-plugin/ipob-glossary/ipob-glossary.php', 'w', encoding='utf-8') as f:
        f.write(c)
    print('Reverted to one-link-per-text-node with linked_slugs tracking')
else:
    print('ERROR: old_block not found')
