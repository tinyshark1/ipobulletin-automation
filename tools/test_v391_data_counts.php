<?php
// Mock WordPress environment to test v3.9.1 data functions directly against live web APIs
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
function get_option($k, $d = array()) { return $d; }
function wp_parse_args($a, $b) { return array_merge($b, (array)$a); }
function is_wp_error($r) { return isset($r['error']); }
function wp_remote_retrieve_response_code($r) { return $r['code'] ?? 500; }
function wp_remote_retrieve_body($r) { return $r['body'] ?? ''; }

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

require_once __DIR__ . '/../scratch/theme_v391/ipobulletin-v3.9.1/inc/class-ipo-data.php';

echo "=== Testing v3.9.1 Data Layer ===\n";

$snapshot = IPOB_Data::get_merged_snapshot();
echo "Total merged snapshot rows: " . count($snapshot) . "\n";

$upcoming = array_values(array_filter((array)$snapshot, function($r) {
    return strtolower($r['status']) === 'upcoming';
}));
echo "Upcoming rows: " . count($upcoming) . "\n";

$open = array_values(array_filter((array)$snapshot, function($r) {
    return strtolower($r['status']) === 'open';
}));
echo "Open rows: " . count($open) . "\n";

$listed = IPOB_Data::get_calendar_data('listed');
echo "Listed rows: " . count($listed) . "\n";

// GMP page logic from page-gmp-updates.php
$now = time();
$four_months_out = strtotime('+4 months', $now);
$gmp_rows = array_values(array_filter((array)$snapshot, function($r) use ($four_months_out) {
    $status = strtolower($r['status']);
    if ('open' === $status) return true;
    if ('upcoming' === $status) {
        if (!$r['open_date']) return true;
        $t = strtotime($r['open_date']);
        return !$t || $t <= $four_months_out;
    }
    return false;
}));

// Fold in listed
$seen = array();
foreach ($gmp_rows as $r) {
    $seen[IPOB_Data::normalize_name($r['name'])] = true;
}
$two_months_ago = strtotime('-2 months', $now);
foreach ((array)$listed as $l) {
    $k = IPOB_Data::normalize_name($l['companyName'] ?? ($l['name'] ?? ''));
    if (isset($seen[$k])) continue;
    $seen[$k] = true;
    $gmp_rows[] = array(
        'name' => $l['companyName'] ?? ($l['name'] ?? ''),
        'status' => 'listed',
        'gmp' => null,
    );
}
echo "GMP Updates rows: " . count($gmp_rows) . "\n";
