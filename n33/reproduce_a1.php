<?php
define('ABSPATH', __DIR__);
define('IPOB_GLOSSARY_MAXLINKS', 20);
function add_action() {} function add_filter() {} function add_rewrite_rule() {}
function register_activation_hook() {} function register_deactivation_hook() {}
function register_post_type() {} function register_rest_route() {} function wp_register_style() {}
function wp_register_script() {} function wp_enqueue_style() {} function wp_enqueue_script() {}
function is_admin() { return false; } function is_feed() { return false; } function is_singular() { return false; }
function get_query_var() { return false; } function locate_template() { return ''; }
function esc_url( $s ) { return $s; } function esc_url_raw( $s ) { return $s; }
function esc_attr( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES ); }
function wp_strip_all_tags( $s ) { return strip_tags( (string) $s ); }
function wp_trim_words( $s, $n = 20 ) { return $s; }
function get_the_title( $p = null ) { return is_object( $p ) ? $p->post_title : 'Term'; }
function get_permalink( $p = null ) { return 'https://ipobulletin.com/glossary/' . ( is_object( $p ) ? $p->post_name : 'term' ) . '/'; }
function get_post_meta( $id, $k, $single = true ) { return ''; }
function get_posts( $args = array() ) {
    static $posts = null;
    if ($posts !== null) return $posts;
    $json = json_decode( file_get_contents( __DIR__ . '/../wp-plugin/ipob-glossary/data/glossary_terms.json' ), true );
    $posts = array();
    $i = 100;
    foreach ($json['terms'] as $t) {
        $posts[] = (object) array(
            'ID' => $i++,
            'post_name' => $t['slug'],
            'post_title' => $t['title'],
            'post_excerpt' => $t['short'] ?? '',
            'post_content' => $t['definition'] ?? '',
            'post_date' => '2026-10-25 00:00:00',
            'post_status' => 'publish'
        );
    }
    return $posts;
}

require_once __DIR__ . '/../wp-plugin/ipob-glossary/ipob-glossary.php';

// Test with real post content containing GMP and lot size
$sample = '<p>The GMP for this issue is attractive.</p><p>The lot size is 1200 shares.</p><p>Apply via ASBA.</p>';
$linked = ipob_glossary_autolink( $sample );

echo "ORIGINAL: " . $sample . "\n";
echo "LINKED:   " . $linked . "\n";
echo "Has GMP link? " . (strpos($linked, 'data-term="gmp"') !== false ? "YES" : "NO") . "\n";
echo "Has lot-size link? " . (strpos($linked, 'data-term="lot-size"') !== false ? "YES" : "NO") . "\n";
echo "Has ASBA link? " . (strpos($linked, 'data-term="asba"') !== false ? "YES" : "NO") . "\n";
