import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"

php_code = """
function test_ip($ip) {
    if (empty($ip) || !filter_var($ip, FILTER_VALIDATE_IP)) {
        return false;
    }
    // Unwrap IPv4-mapped IPv6 (::ffff:192.0.2.128 or ::ffff:c000:0280)
    $check_ip = $ip;
    if (preg_match('/^::ffff:(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})$/i', $ip, $m)) {
        $check_ip = $m[1];
    }
    // Check RFC1918, RFC4193 (ULA), RFC4291 (Link-local), loopback
    if (filter_var($check_ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE) === false) {
        return true;
    }
    return false;
}

$ips = [
    '127.0.0.1' => true,
    '10.0.0.1' => true,
    '172.16.5.1' => true,
    '192.168.1.1' => true,
    '::1' => true,
    'fe80::1' => true,
    'fc00::1' => true,
    'fd12:3456::1' => true,
    '::ffff:127.0.0.1' => true,
    '::ffff:10.0.0.1' => true,
    '::ffff:192.168.1.1' => true,
    '8.8.8.8' => false,
    '104.16.0.1' => false,
    '2606:4700::1' => false,
    '::ffff:8.8.8.8' => false,
];

foreach ($ips as $ip => $expected) {
    $res = test_ip($ip);
    $status = ($res === $expected) ? 'PASS' : 'FAIL';
    echo "[$status] $ip: got " . ($res ? 'true' : 'false') . ", expected " . ($expected ? 'true' : 'false') . "\\n";
}
"""

res = subprocess.run([str(PHP_EXE), "-r", php_code], capture_output=True, text=True)
print(res.stdout)
