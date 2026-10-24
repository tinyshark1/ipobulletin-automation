import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

TEST_PHP = """<?php
$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['SERVER_NAME'] = '127.0.0.1';
$_SERVER['SERVER_PORT'] = '8888';
$_SERVER['REQUEST_URI'] = '/upcoming-ipos/';
$_SERVER['REQUEST_METHOD'] = 'GET';
$_SERVER['SCRIPT_NAME'] = '/index.php';
$_SERVER['SCRIPT_FILENAME'] = __DIR__ . '/index.php';
$_SERVER['PHP_SELF'] = '/index.php';

// Filter wp_redirect to see caller
add_filter('wp_redirect', function($location, $status) {
    echo "\\n[WP_REDIRECT CALLED]\\n";
    echo "Location: $location\\n";
    echo "Status: $status\\n";
    echo "Backtrace:\\n";
    $bt = debug_backtrace(DEBUG_BACKTRACE_IGNORE_ARGS);
    foreach ($bt as $idx => $step) {
        $file = $step['file'] ?? 'unknown';
        $line = $step['line'] ?? 0;
        $func = $step['function'] ?? 'unknown';
        echo "  #$idx $file:$line -> $func()\\n";
    }
    return $location;
}, 10, 2);

require_once __DIR__ . '/index.php';
"""

test_file = WP_DIR / "debug_redirect.php"
test_file.write_text(TEST_PHP, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(test_file)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
