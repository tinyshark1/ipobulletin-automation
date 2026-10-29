import re

with open('wp-plugin/ipob-glossary/ipob-glossary.php', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Version
c = c.replace('* Version: 1.1.1', '* Version: 1.1.2')
c = c.replace("define( 'IPOB_GLOSSARY_MAXLINKS', 20 );", "define( 'IPOB_GLOSSARY_MAXLINKS', 10 );")
c = c.replace("'1.1.1'", "'1.1.2'")

# 2. Fallback in ipob_glossary_terms
old_terms = """\tforeach ( $posts as $p ) {
\t\t$definition = (string) get_post_meta( $p->ID, '_ipob_definition', true );"""
new_terms = """\tif ( ! empty( $posts ) ) {
\t\tforeach ( $posts as $p ) {
\t\t\t$definition = (string) get_post_meta( $p->ID, '_ipob_definition', true );"""
if old_terms in c:
    c = c.replace(old_terms, new_terms)
else:
    print("WARNING: old_terms not matched")

old_terms_end = """\t\t$terms[ $p->post_name ] = array(
\t\t\t'id'         => (int) $p->ID,
\t\t\t'title'      => get_the_title( $p ),
\t\t\t'definition' => $definition,
\t\t\t'short'      => $short,
\t\t\t'kind'       => $kind ?: 'term',
\t\t\t'url'        => get_permalink( $p ),
\t\t);
\t}
\treturn $terms;"""

new_terms_end = """\t\t$terms[ $p->post_name ] = array(
\t\t\t'id'         => (int) $p->ID,
\t\t\t'title'      => get_the_title( $p ),
\t\t\t'definition' => $definition,
\t\t\t'short'      => $short,
\t\t\t'kind'       => $kind ?: 'term',
\t\t\t'url'        => get_permalink( $p ),
\t\t);
\t\t}
\t}
\tif ( empty( $terms ) && function_exists( 'ipob_glossary_load_terms' ) ) {
\t\t$seed = ipob_glossary_load_terms();
\t\tif ( is_array( $seed ) ) {
\t\t\tforeach ( $seed as $t ) {
\t\t\t\t$s = $t['slug'];
\t\t\t\t$u = function_exists( 'home_url' ) ? home_url( '/glossary/' . $s . '/' ) : ( '/glossary/' . $s . '/' );
\t\t\t\t$terms[ $s ] = array(
\t\t\t\t\t'id'         => 0,
\t\t\t\t\t'title'      => $t['title'],
\t\t\t\t\t'definition' => $t['definition'] ?? '',
\t\t\t\t\t'short'      => $t['short'] ?? ( $t['definition'] ?? '' ),
\t\t\t\t\t'kind'       => $t['kind'] ?? 'term',
\t\t\t\t\t'url'        => $u,
\t\t\t\t);
\t\t\t}
\t\t}
\t}
\treturn $terms;"""
if old_terms_end in c:
    c = c.replace(old_terms_end, new_terms_end)
else:
    print("WARNING: old_terms_end not matched")

# 3. Skip tags (add button)
old_skip = "$skip_tags = array( 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'code', 'pre', 'th', 'script', 'style' );"
new_skip = "$skip_tags = array( 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'button', 'code', 'pre', 'th', 'script', 'style' );"
if old_skip in c:
    c = c.replace(old_skip, new_skip)
else:
    print("WARNING: old_skip not matched")

# 4. Exclude term on own page
old_used = """\t$used       = array();
\t$link_count = 0;"""
new_used = """\t$used       = array();
\t$link_count = 0;
\t$current_slug = '';
\tif ( function_exists( 'is_singular' ) && is_singular( IPOB_GLOSSARY_CPT ) ) {
\t\t$curr_post = function_exists( 'get_post' ) ? get_post() : null;
\t\tif ( $curr_post && isset( $curr_post->post_name ) ) {
\t\t\t$current_slug = $curr_post->post_name;
\t\t}
\t}
\tif ( '' !== $current_slug ) {
\t\t$used[ $current_slug ] = true;
\t}"""
if old_used in c:
    c = c.replace(old_used, new_used)
else:
    print("WARNING: old_used not matched")

# 5. Expand needles for acronyms and parenthetical titles
old_needles = """\t$needles = array();
\tforeach ( $terms as $slug => $t ) {
\t\t$needles[ $t['title'] ] = $slug;
\t}"""
new_needles = """\t$needles = array();
\tforeach ( $terms as $slug => $t ) {
\t\t$title = $t['title'];
\t\t$needles[ $title ] = $slug;
\t\tif ( preg_match( '/^(.+?)\s*\((.+?)\)$/', $title, $m ) ) {
\t\t\t$primary = trim( $m[1] );
\t\t\t$alt     = trim( $m[2] );
\t\t\tif ( strlen( $primary ) >= 2 && ! isset( $needles[ $primary ] ) ) {
\t\t\t\t$needles[ $primary ] = $slug;
\t\t\t}
\t\t\tif ( strlen( $alt ) >= 3 && ! isset( $needles[ $alt ] ) ) {
\t\t\t\t$needles[ $alt ] = $slug;
\t\t\t}
\t\t}
\t}"""
if old_needles in c:
    c = c.replace(old_needles, new_needles)
else:
    print("WARNING: old_needles not matched")

with open('wp-plugin/ipob-glossary/ipob-glossary.php', 'w', encoding='utf-8') as f:
    f.write(c)

print('Done writing updated wp-plugin/ipob-glossary/ipob-glossary.php')
