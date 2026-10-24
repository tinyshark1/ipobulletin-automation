import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

# Step through wp-settings.php
code = """<?php
$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['SERVER_NAME'] = '127.0.0.1';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REQUEST_METHOD'] = 'GET';

require_once __DIR__ . '/wp-config.php';
// wp-config.php requires wp-settings.php at the end!
"""

tfile = WP_DIR / "test_step.php"
tfile.write_text(code, encoding="utf-8")

# Let's inspect the last line of wp-config.php
# In wp-config.php, line 38 is require_once ABSPATH . 'wp-settings.php';
# What happens inside wp-settings.php?
# Let's add register_shutdown_function to catch fatal error or exit
code2 = """<?php
register_shutdown_function(function() {
    $err = error_get_last();
    echo "\\n[SHUTDOWN] Last error:\\n";
    print_r($err);
});

$_SERVER['HTTP_HOST'] = '127.0.0.1:8888';
$_SERVER['SERVER_NAME'] = '127.0.0.1';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REQUEST_METHOD'] = 'GET';

require_once __DIR__ . '/wp-config.php';
echo "SUCCESS BOOTED\\n";
"""

tfile.write_text(code2, encoding="utf-8")
res = subprocess.run([str(PHP_EXE), str(tfile)], capture_output=True, text=True, cwd=str(WP_DIR))
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
