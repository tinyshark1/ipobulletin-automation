<?php
/**
 * Fixture stand-in for api.ipobulletin.com used by the hub integration tests and local screenshots.
 * Run: php -S 127.0.0.1:8090 tests/wp/mock_api.php
 */
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
parse_str((string) parse_url($_SERVER['REQUEST_URI'], PHP_URL_QUERY), $q);
header('Content-Type: application/json; charset=utf-8');
$asof = '2026-10-01T04:00:00Z';

// 1. Markets endpoint (Build Step 2)
if ($path === '/markets' || $path === '/api/v1/markets') {
  $markets_file = dirname(dirname(__DIR__)) . '/data/markets.json';
  if (file_exists($markets_file)) {
    echo file_get_contents($markets_file);
  } else {
    echo json_encode([
      'updated_at' => gmdate('Y-m-d\TH:i:s\Z'),
      'updated_at_ist' => wp_date ? wp_date('d M Y, H:i') . ' IST' : date('d M Y, H:i') . ' IST',
      'source' => 'Yahoo Finance via IPO Bulletin API',
      'status' => 'ok',
      'indices' => [
        'NIFTY 50' => ['value' => 22811.35, 'change_pct' => -0.34, 'status' => 'closed', 'time' => 1792576868, 'as_of' => '21 Oct 2026, 15:31 IST', 'source' => 'Yahoo Finance (^NSEI)'],
        'BANK NIFTY' => ['value' => 54976.9, 'change_pct' => -0.92, 'status' => 'closed', 'time' => 1792576868, 'as_of' => '21 Oct 2026, 15:31 IST', 'source' => 'Yahoo Finance (^NSEBANK)'],
        'SENSEX' => ['value' => 73709.69, 'change_pct' => -0.19, 'status' => 'closed', 'time' => 1792576950, 'as_of' => '21 Oct 2026, 15:32 IST', 'source' => 'Yahoo Finance (^BSESN)'],
        'INDIA VIX' => ['value' => 15.68, 'change_pct' => 6.11, 'status' => 'active', 'time' => 1792577603, 'as_of' => '21 Oct 2026, 15:43 IST', 'source' => 'Yahoo Finance (^INDIAVIX)'],
        'GOLD' => ['value' => 4131.7, 'change_pct' => -0.44, 'status' => 'active', 'time' => 1792635757, 'as_of' => '22 Oct 2026, 07:52 IST', 'source' => 'Yahoo Finance (GC=F)'],
        'BRENT CRUDE' => ['value' => 110.19, 'change_pct' => 1.26, 'status' => 'active', 'time' => 1792635753, 'as_of' => '22 Oct 2026, 07:52 IST', 'source' => 'Yahoo Finance (BZ=F)'],
        'USDINR' => ['value' => 94.45, 'change_pct' => 0.0, 'status' => 'active', 'time' => 1792636350, 'as_of' => '22 Oct 2026, 08:02 IST', 'source' => 'Yahoo Finance (INR=X)'],
      ]
    ]);
  }
  exit;
}

$ipos = [
  ['ipo_name' => 'Acme Smart Rings Limited', 'isin' => 'INE000A01011', 'price_band_low' => 210, 'price_band_high' => 222,
   'lot_size' => 67, 'open_date' => '2026-09-24', 'close_date' => '2026-09-26', 'allotment_date' => '2026-09-29',
   'refund_date' => '2026-09-30', 'listing_date' => '2026-10-01', 'board' => 'mainboard',
   'issue_price' => 222, 'listing_price' => 251.5, 'retail_allotment_ratio' => '1 in 9 applications'],
  ['ipo_name' => 'Delta Foods SME Limited', 'price_band_low' => 70, 'price_band_high' => 75, 'lot_size' => 1600,
   'open_date' => '2026-10-06', 'close_date' => '2026-10-08', 'board' => 'sme'],
];
if ($path === '/api/v1/ipos/upcoming') { echo json_encode(['as_of' => $asof, 'data' => $ipos]); exit; }
if ($path === '/api/v1/ipos/acme-smart-rings/gmp') {
  echo json_encode(['as_of' => $asof, 'data' => [
    ['date' => '2026-09-22', 'gmp' => 18], ['date' => '2026-09-24', 'gmp' => 24], ['date' => '2026-09-26', 'gmp' => 31]]]); exit;
}
if ($path === '/api/v1/ipos/subscription' && ($q['ipo_name'] ?? '') === 'Acme Smart Rings') {
  echo json_encode(['as_of' => $asof, 'data' => [
    ['day' => 1, 'qib' => 0.42, 'nii' => 1.9, 'retail' => 2.4, 'total' => 1.6],
    ['day' => 2, 'qib' => 1.1, 'nii' => 5.2, 'retail' => 4.9, 'total' => 3.7],
    ['day' => 3, 'qib' => 48.3, 'nii' => 61.0, 'retail' => 12.4, 'total' => 38.9],
    ['day' => 4, 'qib' => null, 'nii' => 1, 'retail' => 1, 'total' => 1]]]); exit;   // incomplete row -> dropped
}
http_response_code(404); echo '{"detail":"Not Found"}';
