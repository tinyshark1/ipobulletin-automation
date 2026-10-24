<?php
define('ABSPATH', __DIR__ . '/');
define('HOUR_IN_SECONDS', 3600);
define('MINUTE_IN_SECONDS', 60);
define('WEEK_IN_SECONDS', 604800);
define('IPOB_CACHE_TTL', 3600);
define('IPOB_GMP_CACHE_TTL', 1200);

$transients = array();
function get_transient($k) { global $transients; return $transients[$k] ?? false; }
function set_transient($k, $v, $exp) { global $transients; $transients[$k] = $v; return true; }
function sanitize_key($k) { return preg_replace('/[^a-z0-9_-]/', '', strtolower($k)); }
function sanitize_title($t) { return preg_replace('/[^a-z0-9-]+/', '-', strtolower($t)); }
function sanitize_text_field($t) { return trim(strip_tags((string)$t)); }
function get_option($k, $d = array()) { return $d; }
function wp_parse_args($a, $b) { return array_merge($b, (array)$a); }
function is_wp_error($r) { return isset($r['error']); }
function wp_remote_retrieve_response_code($r) { return $r['code'] ?? 500; }
function wp_remote_retrieve_body($r) { return $r['body'] ?? ''; }
function wp_date($fmt) { return date($fmt); }
function current_time($type = 'mysql') { return $type === 'timestamp' ? time() : date('Y-m-d H:i:s'); }
function taxonomy_exists($tax) { return false; }
function get_term_by() { return false; }

function wp_remote_get($url, $args = array()) {
    $timeout = $args['timeout'] ?? 10;
    $ch = curl_init($url);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_TIMEOUT, $timeout);
    curl_setopt($ch, CURLOPT_USERAGENT, 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)');
    curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
    if (!empty($args['headers'])) {
        $headers = array();
        foreach ($args['headers'] as $k => $v) {
            $headers[] = "$k: $v";
        }
        curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
    }
    $body = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err = curl_error($ch);
    curl_close($ch);
    if ($err) {
        return array('error' => $err, 'code' => 500, 'body' => '');
    }
    return array('code' => $code, 'body' => $body);
}

$theme_v4_class = file_exists(__DIR__ . '/../scratch/wordpress/wp-content/themes/ipobulletin-v4/inc/class-ipo-data.php')
    ? __DIR__ . '/../scratch/wordpress/wp-content/themes/ipobulletin-v4/inc/class-ipo-data.php'
    : __DIR__ . '/../wp-theme/ipobulletin-v4/inc/class-ipo-data.php';
require_once $theme_v4_class;

$snapshot = IPOB_Data::get_merged_snapshot();
$now = time();
$four_months_out = strtotime('+4 months', $now);
$gmp_rows = array_values(array_filter((array)$snapshot, function($r) use ($four_months_out) {
    $status = strtolower($r['status'] ?? '');
    if ('open' === $status) return true;
    if ('upcoming' === $status) {
        if (empty($r['open_date'])) return true;
        $t = strtotime($r['open_date']);
        return !$t || $t <= $four_months_out;
    }
    return false;
}));
$seen = array();
foreach ($gmp_rows as $r) {
    $seen[IPOB_Data::normalize_name($r['name'])] = true;
}
$calendar_listed = IPOB_Data::get_calendar_data('listed');
$two_months_ago = strtotime('-2 months', $now);
foreach ((array)$calendar_listed as $ipo) {
    $d = $ipo['listingDate'] ?? '';
    if (!$d || strtotime($d) < $two_months_ago) continue;
    $name = $ipo['companyName'] ?? ($ipo['name'] ?? '');
    if (!$name) continue;
    $key = IPOB_Data::normalize_name($name);
    if (isset($seen[$key])) continue;
    $seen[$key] = true;
    $gmp_rows[] = array(
        'name' => $name,
        'status' => 'listed',
        'listingDate' => $d,
        'raw' => $ipo,
    );
}

foreach ((array)IPOB_Data::get_exchange_scrape_feed() as $row) {
    if ('closed' !== strtolower($row['status'] ?? '')) continue;
    if (!empty($row['listing_date']) && strtotime($row['listing_date']) <= $now) continue;
    $key = IPOB_Data::normalize_name($row['name']);
    if (isset($seen[$key])) continue;
    $seen[$key] = true;
    $gmp_rows[] = array(
        'name' => $row['name'],
        'status' => 'awaiting-listing',
        'listingDate' => $row['listing_date'] ?? '',
        'raw' => $row,
    );
}

echo json_encode($gmp_rows);
