<?php
define('WP_INSTALLING', false);
require_once __DIR__ . '/../scratch/wordpress/wp-load.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';

echo "=== Matching Featured Images to Local Posts (Theme v4 rc11) ===\n";

$uploads = wp_upload_dir();
$upload_path = $uploads['path'];
wp_mkdir_p($upload_path);

$image_sources = array(
    'tata' => __DIR__ . '/../assets/tata-capital-ipo-valuation-nbfc-mandate-peer-benchmarks-vs-bajaj.jpg',
    'oil'  => 'C:/Users/Raj K Verma/.gemini/antigravity/brain/b6e68f2f-a515-4509-b3de-93ac8368afe0/crude_oil_tanker_jamnagar_1792241177445.jpg',
    'rbi'  => 'C:/Users/Raj K Verma/.gemini/antigravity/brain/b6e68f2f-a515-4509-b3de-93ac8368afe0/rbi_mumbai_mint_road_1792241157068.jpg',
);

$attached_ids = array();
foreach ($image_sources as $key => $src_file) {
    if (!file_exists($src_file)) {
        echo "Missing source: $src_file\n";
        continue;
    }
    $filename = basename($src_file);
    $dest_file = $upload_path . '/' . $filename;
    copy($src_file, $dest_file);

    $filetype = wp_check_filetype($filename, null);
    $attachment = array(
        'post_mime_type' => $filetype['type'],
        'post_title'     => sanitize_file_name($filename),
        'post_content'   => '',
        'post_status'    => 'inherit'
    );
    $attach_id = wp_insert_attachment($attachment, $dest_file);
    $attach_data = wp_generate_attachment_metadata($attach_id, $dest_file);
    wp_update_attachment_metadata($attach_id, $attach_data);
    $attached_ids[$key] = $attach_id;
    echo "Created attachment ID $attach_id for $filename ($key)\n";
}

// Update local posts: assign strictly matching image or clear thumbnail so theme demonstrates graceful collapse
$posts = get_posts(array('numberposts' => 50, 'post_status' => 'publish'));
foreach ($posts as $p) {
    $title_lower = strtolower($p->post_title);
    
    if (strpos($title_lower, 'tata capital') !== false && isset($attached_ids['tata'])) {
        set_post_thumbnail($p->ID, $attached_ids['tata']);
        echo "[MATCH] Set Tata Capital image on Post {$p->ID}: '{$p->post_title}'\n";
    } elseif ((strpos($title_lower, 'sensex') !== false || strpos($title_lower, 'oil') !== false) && isset($attached_ids['oil'])) {
        set_post_thumbnail($p->ID, $attached_ids['oil']);
        echo "[MATCH] Set Crude Oil Tanker image on Post {$p->ID}: '{$p->post_title}'\n";
    } elseif ((strpos($title_lower, 'sanjay doshi') !== false || strpos($title_lower, 'wealth') !== false) && isset($attached_ids['rbi'])) {
        set_post_thumbnail($p->ID, $attached_ids['rbi']);
        echo "[MATCH] Set RBI Mumbai image on Post {$p->ID}: '{$p->post_title}'\n";
    } else {
        // Clear thumbnail to prevent cross-company reuse and test container collapse
        delete_post_thumbnail($p->ID);
        echo "[COLLAPSE] Cleared thumbnail on Post {$p->ID}: '{$p->post_title}'\n";
    }
}

echo "=== Done Matching Featured Images ===\n";
