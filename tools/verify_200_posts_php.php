<?php
/**
 * Direct PHP acceptance test verifying Theme v4 the_content filter across all 200 posts.
 */
require_once __DIR__ . '/../scratch/wordpress/wp-load.php';

$cache_file = __DIR__ . '/live_200_posts_cache.json';
if ( ! file_exists( $cache_file ) ) {
    die( "Cache file missing.\n" );
}

$posts = json_decode( file_get_contents( $cache_file ), true );
echo "Testing " . count( $posts ) . " posts via WordPress apply_filters('the_content')...\n\n";

$checked = 0;
$passed = 0;
$failed = 0;
$failures = array();
$ratios = array();

function clean_text( $html ) {
    // Strip style tags
    $no_style = preg_replace( '/<style[^>]*>.*?<\/style>/is', '', $html );
    // Strip HTML tags
    $no_tags = strip_tags( $no_style );
    // Decode entities
    $decoded = html_entity_decode( $no_tags, ENT_QUOTES | ENT_HTML5, 'UTF-8' );
    // Normalize whitespace
    return trim( preg_replace( '/\s+/', ' ', $decoded ) );
}

foreach ( $posts as $p ) {
    $pid = $p['id'];
    $title = $p['title'];
    $rest_html = $p['content_rendered'];
    $rest_clean = clean_text( $rest_html );
    $rest_len = mb_strlen( $rest_clean, 'UTF-8' );

    $wp_post = get_post( $pid );
    if ( ! $wp_post ) {
        $failed++;
        $checked++;
        $failures[] = array(
            'id' => $pid,
            'title' => $title,
            'page_len' => 0,
            'rest_len' => $rest_len,
            'ratio' => 0.0,
            'reason' => 'Post not found in database',
        );
        continue;
    }

    // Set global post and loop context
    $GLOBALS['post'] = $wp_post;
    setup_postdata( $wp_post );

    $filtered_content = apply_filters( 'the_content', $wp_post->post_content );
    $filtered_clean = clean_text( $filtered_content );
    $filtered_len = mb_strlen( $filtered_clean, 'UTF-8' );

    $ratio = $rest_len > 0 ? ( $filtered_len / $rest_len ) : 1.0;
    $ratios[] = $ratio;
    $checked++;

    if ( $ratio < 0.90 ) {
        $failed++;
        $failures[] = array(
            'id' => $pid,
            'title' => $title,
            'page_len' => $filtered_len,
            'rest_len' => $rest_len,
            'ratio' => round( $ratio * 100, 2 ),
            'reason' => 'Text retention < 90%',
        );
    } else {
        $passed++;
    }
}

$pass_rate = $checked > 0 ? ( $passed / $checked * 100 ) : 0;
$avg_ratio = count( $ratios ) > 0 ? ( array_sum( $ratios ) / count( $ratios ) * 100 ) : 0;
$min_ratio = count( $ratios ) > 0 ? ( min( $ratios ) * 100 ) : 0;

echo "================================================================================\n";
echo "PHP CLI DIRECT 200-POST FILTER TEST RESULTS\n";
echo "================================================================================\n";
echo "Total Checked: $checked\n";
echo "Passed (>=90%): $passed\n";
echo "Failed (<90%): $failed\n";
echo sprintf( "Pass Rate: %.2f%%\n", $pass_rate );
echo sprintf( "Average Retention: %.2f%%\n", $avg_ratio );
echo sprintf( "Minimum Retention: %.2f%%\n", $min_ratio );
echo "================================================================================\n\n";

if ( empty( $failures ) ) {
    echo "✓ ALL 200 POSTS PASSED. Zero content truncation detected!\n";
} else {
    echo "✗ FAILURES DETECTED:\n";
    print_r( $failures );
}
