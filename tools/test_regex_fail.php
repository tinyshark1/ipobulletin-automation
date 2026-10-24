<?php
require 'scratch/wordpress/wp-load.php';
$p = get_post( 5549 );
$content = $p->post_content;
ini_set('pcre.backtrack_limit', 100000);
$replaced = preg_replace( '/<div[^>]*class=["\'][^"\']*ipob-editorial-byline-card[^"\']*["\'][^>]*>.*?<\/div>\s*<\/div>/is', '', $content );
echo "Post 5549 Len: " . strlen($content) . " | Null? " . var_export(is_null($replaced), true) . " | Error: " . preg_last_error() . PHP_EOL;
